"""Build from v0.6 or replay all new source files against the distributed snapshot."""

import argparse
import json
import shutil
import sqlite3
from collections import Counter
from decimal import Decimal
from pathlib import Path

from adapters import gep, icp, oecd
from build import ROOT, digest
from expand import interval

LOCK = "090ad6fc8f2a54b7c0a1ceb2343073b4c57c50a563fe171b3e47406cc37a94b8"


def encode(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def load(db, inputs):
    manifest = json.loads((ROOT / "macro.json").read_text())
    files = manifest["files"]
    for name, record in files.items():
        if digest(inputs / name) != record["sha256"]:
            raise ValueError("Source digest mismatch " + name)
    ids = dict(db.execute("select iso,m49 from area"))
    cache = {}

    def intern(table, x):
        k = (table, encode(x))
        if k not in cache:
            cache[k] = db.execute(
                f"insert into {table} values(null,?)", (k[1],)
            ).lastrowid
        return cache[k]

    cat = {}
    checks = []
    ex = Counter()
    for r in manifest["releases"]:
        vid, fam, name = r["id"], r["family"], r["file"]
        path = inputs / name
        db.execute(
            "insert into vintage values(?,?,?,?,?,?)",
            (
                vid,
                fam,
                r["label"],
                r["period"],
                files[name]["url"],
                files[name]["sha256"],
            ),
        )
        db.execute("insert into route values(?,?,?)", (vid, r["track"], r["seq"]))
        db.execute(
            "insert into release_clock values(?,?,?,?)", (vid, *interval(r["period"]))
        )
        if fam == "OECD":
            rows = oecd.read(path, r, checks)
        elif fam == "ICP":
            rows = icp.read(path, r)
        elif fam == "GEP":
            rows = gep.read(path, r)
        else:
            raise ValueError(fam)
        batch = []
        held = []
        for series, iso, yr, val, flags, loc, meta in rows:
            if ids.get(iso, 0) <= 0 and not (fam == "GEP" and iso == "WLD"):
                ex[vid, series, iso, "outside_positive_m49"] += 1
                continue
            nano = round(val * Decimal(10**9))
            if val and not nano:
                held.append((series, ids[iso], yr, vid, "below_fixed_point_resolution"))
            profile = (
                "macro",
                {"GEP": "WB_GEP", "OECD": "OECD_EO", "ICP": "WB_ICP"}[fam],
                "benchmark" if fam == "ICP" else "E",
                "primary",
                flags["Units"],
                "currency_review" if series.endswith("_PPP") else "within_track",
            )
            if cat.setdefault(series, profile) != profile:
                raise ValueError("Unit drift")
            batch.append(
                (
                    series,
                    ids[iso],
                    yr,
                    vid,
                    str(val),
                    nano,
                    intern("signature", flags),
                    intern("metadata", dict(r, **meta)),
                    name + "#" + loc,
                    "",
                    "",
                )
            )
        if not batch:
            raise ValueError("Empty release")
        db.executemany("insert into obs values(?,?,?,?,?,?,?,?,?,?,?)", batch)
        db.executemany("insert into quality values(?,?,?,?,?)", held)
    db.executemany(
        "insert into catalog values(?,?,?,?,?,?,?)",
        [(s, *v) for s, v in sorted(cat.items())],
    )
    db.executemany(
        "insert into exclusions values(?,?,?,?,?)",
        [(*t, n) for t, n in sorted(ex.items())],
    )
    db.executemany("insert into reconciliations values(?,?,?,?)", checks)


def replay(path, inputs):
    with sqlite3.connect(":memory:", uri=True) as db:
        db.execute(
            "attach database ? as shipped", (path.resolve().as_uri() + "?mode=ro",)
        )
        db.executescript(
            (ROOT / "docs/base.sql").read_text()
            + "\n"
            + (ROOT / "schema.sql").read_text()
            + "\n"
            + (ROOT / "checkpoint.sql").read_text()
            + "\n"
            + (ROOT / "upgrade.sql").read_text()
            + "\n"
            + (ROOT / "macro.sql").read_text()
            + "\n"
            + (ROOT / "v8.sql").read_text()
            + "\n"
            + (ROOT / "v9.sql").read_text()
        )
        db.execute("insert into area select m49,iso,name from shipped.area")
        load(db, inputs)
        for t, clause in [
            ("obs", "vid between 701 and 799"),
            ("quality", "vid between 701 and 799"),
            ("vintage", "id between 701 and 799"),
            ("route", "vid between 701 and 799"),
            ("catalog", "producer in ('WB_GEP','WB_ICP','OECD_EO')"),
            ("release_clock", "vid between 701 and 799"),
            ("exclusions", "vid between 701 and 799"),
            ("reconciliations", "vid between 701 and 799"),
        ]:

            def read(prefix, where):
                if t == "obs":
                    return db.execute(
                        f"select series,m49,yr,vid,raw,nano,flags,info,locator,lower_raw,upper_raw from {prefix}.obs o join {prefix}.signature s on s.id=o.sig join {prefix}.metadata m on m.id=o.meta where {where} order by series,m49,yr,vid"
                    )
                return iter(
                    sorted(db.execute(f"select * from {prefix}.{t} where {where}"))
                )

            for x, y in zip(read("main", "1"), read("shipped", clause), strict=True):
                if x != y:
                    raise ValueError((t, x, y))
            print("PASS replay", t)


def build(base, inputs, out):
    if digest(base) != LOCK:
        raise ValueError("Expected the published v0.6 SQLite file")
    tmp = out.with_suffix(".partial")
    if out.exists() or tmp.exists() or out == tmp:
        raise FileExistsError(out)
    shutil.copyfile(base, tmp)
    db = sqlite3.connect(tmp)
    try:
        db.execute("pragma foreign_keys=on")
        db.executescript((ROOT / "macro.sql").read_text())
        load(db, inputs)
        db.commit()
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
