"""Version 8: add WDI Database Archives and PRIMAP-hist to the version 7 snapshot.

  python gird_v8.py ../data/gird.sqlite ../inputs-v8 --upgrade-to new.sqlite   build from the locked v0.7 file
  python gird_v8.py new.sqlite ../inputs-v8                                     replay all new files against a v8 file
"""

import argparse
import json
import shutil
import sqlite3
from collections import Counter
from decimal import Decimal
from pathlib import Path

from adapters import primap, wdi
from build import ROOT, digest
from expand import interval
from v8_selection import WDI, gird_series

LOCK = "b522315978b3ba622b8b77e4650d941479ab6a5be5d62f6da35ae79acf810553"
FAMILIES = ("WDI", "PRIMAP")


def encode(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def profile(fam, series):
    if fam == "WDI":
        code = next(c for c in WDI if gird_series(c) == series)
        domain, producer, mechanism, channel, policy, unit = WDI[code]
        return (domain, producer, mechanism, channel, unit, policy)
    return ("climate", "PRIMAP", "C", "primary", "GG_PER_YEAR", "within_track")


def load(db, inputs):
    manifest = json.loads((ROOT / "v8.json").read_text())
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
        db.execute(
            "insert into vintage values(?,?,?,?,?,?)",
            (vid, fam, r["label"], r["period"], files[name]["url"], files[name]["sha256"]),
        )
        db.execute("insert into route values(?,?,?)", (vid, r["track"], r["seq"]))
        db.execute("insert into release_clock values(?,?,?,?)", (vid, *interval(r["period"])))
        rows = {"WDI": wdi.read, "PRIMAP": primap.read}[fam](inputs / name, r)
        batch, held, keys = [], [], set()
        for series, iso, yr, val, flags, loc, meta in rows:
            if ids.get(iso, 0) <= 0:
                ex[vid, series, iso, "outside_positive_m49"] += 1
                continue
            if not 1900 <= yr <= 2100:
                ex[vid, series, iso, "year_outside_range"] += 1
                continue
            key = (series, ids[iso], yr)
            if key in keys:
                # A legacy code and its successor in one edition: keep neither.
                raise ValueError(("Duplicate key", vid, key))
            keys.add(key)
            nano = round(val * Decimal(10**9))
            if val and not nano:
                held.append((series, ids[iso], yr, vid, "below_fixed_point_resolution"))
            p = profile(fam, series)
            if cat.setdefault(series, p) != p:
                raise ValueError("Profile drift " + series)
            if meta.get("source_area") == iso:
                meta = {k: v for k, v in meta.items() if k != "source_area"}
            batch.append(
                (series, ids[iso], yr, vid, str(val), nano, intern("signature", flags),
                 intern("metadata", dict(r, **meta)), name + "#" + loc, "", "")
            )
        if not batch:
            raise ValueError("Empty release " + r["label"])
        db.executemany("insert into obs values(?,?,?,?,?,?,?,?,?,?,?)", batch)
        db.executemany("insert into quality values(?,?,?,?,?)", held)
        print(r["label"], len(batch), flush=True)
    db.executemany("insert into catalog values(?,?,?,?,?,?,?)", [(s, *v) for s, v in sorted(cat.items())])
    db.executemany("insert into exclusions values(?,?,?,?,?)", [(*t, n) for t, n in sorted(ex.items())])


def first_vid():
    return min(r["id"] for r in json.loads((ROOT / "v8.json").read_text())["releases"])


def replay(path, inputs):
    """Rebuild the version 8 rows in memory from the source files and compare them with a v8 file."""
    lo = first_vid()
    with sqlite3.connect(":memory:", uri=True) as db:
        db.execute("attach database ? as shipped", (path.resolve().as_uri() + "?mode=ro",))
        db.executescript("\n".join((ROOT / f).read_text() for f in
                                   ("docs/base.sql", "schema.sql", "checkpoint.sql", "upgrade.sql", "macro.sql", "v8.sql")))
        db.execute("insert into area select m49,iso,name from shipped.area")
        load(db, inputs)
        for t, clause in [
            ("obs", f"vid>={lo}"),
            ("quality", f"vid>={lo}"),
            ("vintage", f"id>={lo}"),
            ("route", f"vid>={lo}"),
            ("catalog", f"series in (select distinct series from shipped.obs where vid>={lo})"),
            ("release_clock", f"vid>={lo}"),
            ("exclusions", f"vid>={lo}"),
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


def build(base, inputs, out):
    if digest(base) != LOCK:
        raise ValueError("Expected the published v0.7 SQLite file")
    tmp = out.with_suffix(".partial")
    if out.exists() or tmp.exists() or out == tmp:
        raise FileExistsError(out)
    shutil.copyfile(base, tmp)
    db = sqlite3.connect(tmp)
    try:
        db.execute("pragma foreign_keys=on")
        db.executescript((ROOT / "v8.sql").read_text())
        load(db, inputs)
        db.commit()
        db.execute("vacuum")
    finally:
        db.close()
    tmp.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("database", type=Path)
    p.add_argument("inputs", type=Path)
    p.add_argument("--upgrade-to", type=Path)
    a = p.parse_args()
    if a.upgrade_to:
        build(a.database, a.inputs, a.upgrade_to)
    else:
        replay(a.database, a.inputs)
