"""Shared machinery for versioned extensions (version 8 onward).

An extension is a manifest (files, releases), a SQL script, the digest of the database it upgrades,
one reader per family and a catalog profile function. build() copies the locked base and loads the
new releases; replay() rebuilds the new rows in memory from the source files and compares them
field by field with a finished database.
"""

import json
import shutil
import sqlite3
from collections import Counter
from decimal import Decimal
from pathlib import Path

from build import ROOT, digest
from expand import interval

BASE_SCRIPTS = ("docs/base.sql", "schema.sql", "checkpoint.sql", "upgrade.sql", "macro.sql")


def encode(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


class Extension:
    def __init__(self, manifest, sql, lock, readers, profile, earlier_sql=()):
        self.manifest, self.sql, self.lock = manifest, sql, lock
        self.readers, self.profile, self.earlier_sql = readers, profile, tuple(earlier_sql)

    def releases(self):
        return json.loads((ROOT / self.manifest).read_text())

    def load(self, db, inputs):
        manifest = self.releases()
        files = manifest["files"]
        for name, record in files.items():
            if digest(inputs / name) != record["sha256"]:
                raise ValueError("Source digest mismatch " + name)
        ids = dict(db.execute("select iso,m49 from area"))
        cache = {}

        def intern(table, x):
            k = (table, encode(x))
            if k not in cache:
                cache[k] = db.execute(f"insert into {table} values(null,?)", (k[1],)).lastrowid
            return cache[k]

        cat, ex = {}, Counter()
        for r in manifest["releases"]:
            vid, fam, name = r["id"], r["family"], r["file"]
            db.execute("insert into vintage values(?,?,?,?,?,?)",
                       (vid, fam, r["label"], r["period"], files[name]["url"], files[name]["sha256"]))
            db.execute("insert into route values(?,?,?)", (vid, r["track"], r["seq"]))
            db.execute("insert into release_clock values(?,?,?,?)", (vid, *interval(r["period"])))
            batch, held, keys = [], [], set()
            for series, iso, yr, val, flags, loc, meta in self.readers[fam](inputs / name, r):
                if ids.get(iso, 0) <= 0:
                    ex[vid, series, iso, "outside_positive_m49"] += 1
                    continue
                if not 1900 <= yr <= 2100:
                    ex[vid, series, iso, "year_outside_range"] += 1
                    continue
                key = (series, ids[iso], yr)
                if key in keys:
                    raise ValueError(("Duplicate key", vid, key))
                keys.add(key)
                nano = round(val * Decimal(10**9))
                if val and not nano:
                    held.append((series, ids[iso], yr, vid, "below_fixed_point_resolution"))
                p = self.profile(fam, series)
                if cat.setdefault(series, p) != p:
                    raise ValueError("Profile drift " + series)
                if meta.get("source_area") == iso:
                    meta = {k: v for k, v in meta.items() if k != "source_area"}
                batch.append((series, ids[iso], yr, vid, str(val), nano, intern("signature", flags),
                              intern("metadata", dict(r, **meta)), name + "#" + loc, "", ""))
            if not batch:
                raise ValueError("Empty release " + r["label"])
            db.executemany("insert into obs values(?,?,?,?,?,?,?,?,?,?,?)", batch)
            db.executemany("insert into quality values(?,?,?,?,?)", held)
            print(r["label"], len(batch), flush=True)
        db.executemany("insert into catalog values(?,?,?,?,?,?,?)", [(s, *v) for s, v in sorted(cat.items())])
        db.executemany("insert into exclusions values(?,?,?,?,?)", [(*t, n) for t, n in sorted(ex.items())])

    def span(self):
        ids = [r["id"] for r in self.releases()["releases"]]
        return min(ids), max(ids)

    def replay(self, path, inputs):
        lo, hi = self.span()
        with sqlite3.connect(":memory:", uri=True) as db:
            db.execute("attach database ? as shipped", (path.resolve().as_uri() + "?mode=ro",))
            db.executescript("\n".join((ROOT / f).read_text() for f in (*BASE_SCRIPTS, *self.earlier_sql, self.sql)))
            db.execute("insert into area select m49,iso,name from shipped.area")
            self.load(db, inputs)
            for t, clause in [
                ("obs", f"vid between {lo} and {hi}"),
                ("quality", f"vid between {lo} and {hi}"),
                ("vintage", f"id between {lo} and {hi}"),
                ("route", f"vid between {lo} and {hi}"),
                ("catalog", f"series in (select distinct series from shipped.obs where vid between {lo} and {hi})"),
                ("release_clock", f"vid between {lo} and {hi}"),
                ("exclusions", f"vid between {lo} and {hi}"),
            ]:
                def read(prefix, where):
                    if t == "obs":
                        return db.execute(
                            f"select series,m49,yr,vid,raw,nano,flags,info,locator,lower_raw,upper_raw from {prefix}.obs o "
                            f"join {prefix}.signature s on s.id=o.sig join {prefix}.metadata m on m.id=o.meta "
                            f"where {where} order by series,m49,yr,vid")
                    return iter(sorted(db.execute(f"select * from {prefix}.{t} where {where}")))

                for x, y in zip(read("main", "1"), read("shipped", clause), strict=True):
                    if x != y:
                        raise ValueError((t, x, y))
                print("PASS replay", t, flush=True)

    def build(self, base, inputs, out):
        if digest(base) != self.lock:
            raise ValueError("Expected the locked base database " + self.lock)
        tmp = out.with_suffix(".partial")
        if out.exists() or tmp.exists() or out == tmp:
            raise FileExistsError(out)
        shutil.copyfile(base, tmp)
        db = sqlite3.connect(tmp)
        try:
            db.execute("pragma foreign_keys=on")
            db.executescript((ROOT / self.sql).read_text())
            self.load(db, inputs)
            db.commit()
            db.execute("vacuum")
        finally:
            db.close()
        tmp.rename(out)


def cli(ext, doc):
    import argparse

    p = argparse.ArgumentParser(description=doc)
    p.add_argument("database", type=Path)
    p.add_argument("inputs", type=Path)
    p.add_argument("--upgrade-to", type=Path)
    a = p.parse_args()
    if a.upgrade_to:
        ext.build(a.database, a.inputs, a.upgrade_to)
    else:
        ext.replay(a.database, a.inputs)
