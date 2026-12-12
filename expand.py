"""Extend a verified version 5 panel with the four acquisition modules."""

import argparse
import calendar
import collections
import importlib
import json
import shutil
import sqlite3
from decimal import Decimal
from pathlib import Path

from build import ROOT, acquire, digest

LOCK = "966045ec42b49e5c4b5ee51bd019bfc597b443c51550e37f9c16789286a81e25"
SPEC = {
    "ucdp": ("governance", "UCDP", "event", "deaths"),
    "mpd": ("macro", "MPD", "mixed", "2011_international_dollars"),
    "edgar": ("climate", "JRC_EDGAR", "D", "MtCO2eq_AR5_year"),
    "gcp": ("climate", "GCP", "D", "MtCO2"),
}


def interval(period):
    import datetime

    if len(period) == 4:
        return "year", period + "-01-01", period + "-12-31"
    if len(period) == 7:
        day = calendar.monthrange(*map(int, period.split("-")))[1]
        return "month", period + "-01", f"{period}-{day}"
    datetime.date.fromisoformat(period)
    return "day", period, period


def quality(r, n):
    if r.low and not Decimal(r.low) <= Decimal(str(r.value)) <= Decimal(r.high):
        return "estimate_outside_reported_range"
    if r.series.startswith("MPD_PC") and not n:
        return "zero_output_per_person"
    if n == 0 and Decimal(str(r.value)) != 0:
        return "below_fixed_point_resolution"


def ingest(db, raw, fetch):
    db.executescript((ROOT / "upgrade.sql").read_text())
    db.executemany(
        "insert into release_clock values(?,?,?,?)",
        [(vid, *interval(p)) for vid, p in db.execute("select id,period from vintage")],
    )
    geo = dict(db.execute("select iso,m49 from area where m49>0"))
    db.execute("update route set seq=seq+6 where track='GCP'")
    seq = collections.Counter()
    sig = {
        ("GCP_FOSSIL_CO2", ""): db.execute(
            "select sig from obs where series='GCP_FOSSIL_CO2' limit 1"
        ).fetchone()[0]
    }
    for e in json.loads((ROOT / "expansion.json").read_text()):
        vid, f, label, date = [e[k] for k in ("id", "adapter", "label", "period")]
        paths = acquire(raw, e, fetch)
        domain, producer, kind, default_unit = SPEC[f]
        source = e["files"][0]
        db.execute(
            "insert into vintage values(?,?,?,?,?,?)",
            (vid, f.upper(), label, date, source["url"], source["sha256"]),
        )
        db.execute("insert into release_clock values(?,?,?,?)", (vid, *interval(date)))
        meta = db.execute(
            "insert into metadata(info) values(?)", (json.dumps(e),)
        ).lastrowid
        seq[f] += 1
        db.execute("insert into route values(?,?,?)", (vid, f.upper(), seq[f]))

        def report(name, n, err):
            db.execute(
                "insert into reconciliations values(?,?,?,?)",
                (vid, name, int(n), float(err)),
            )

        rows = []
        flags = []
        skip = collections.Counter()
        for r in importlib.import_module("adapters." + f).read(paths, e, report):
            s, k, y = r.series, r.iso, r.year
            if k not in geo:
                skip[s, k, "outside_crosswalk"] += 1
                continue
            if (s, r.variant) not in sig:
                unit = {
                    "MPD_PC_1990": "1990_GK_dollars",
                    "MPD_POP": "thousand_people",
                }.get(s, default_unit)
                policy = "growth_only" if s.startswith("MPD_PC") else "within_track"
                db.execute(
                    "insert or ignore into catalog values(?,?,?,?,?,?,?)",
                    (s, domain, producer, kind, "primary", unit, policy),
                )
                sig[s, r.variant] = db.execute(
                    "insert into signature(flags) values(?)",
                    (json.dumps(dict(Series=s, Units=unit, SourceField=r.variant)),),
                ).lastrowid
            d = Decimal(str(r.value))
            if not d.is_finite() or d < 0 or y < 1900 or y > int(date[:4]):
                raise ValueError((vid, r))
            n = round(d * 10**9)
            key = s, geo[k], y, vid
            issue = quality(r, n)
            if issue:
                flags.append((*key, issue))
            rows.append(
                (
                    *key,
                    str(r.value),
                    n,
                    sig[s, r.variant],
                    meta,
                    r.locator,
                    r.low,
                    r.high,
                )
            )
        if len(rows) < 1000 or len({r[1] for r in rows}) < 50:
            raise ValueError((label, len(rows)))
        db.executemany("insert into obs values(?,?,?,?,?,?,?,?,?,?,?)", sorted(rows))
        db.executemany("insert into quality values(?,?,?,?,?)", flags)
        db.executemany(
            "insert into exclusions values(?,?,?,?,?)",
            [(vid, *key, n) for key, n in skip.items()],
        )
        report("included_cells", len(rows), 0)
        print(label, len(rows), len(flags), flush=True)
    if db.execute("pragma foreign_key_check").fetchone():
        raise ValueError("Orphan record")
    db.commit()


def expand(base, raw, out, fetch=False):
    if digest(base) != LOCK:
        raise ValueError("Use gird.sqlite from the unmodified 0.5.0 data distribution")
    tmp = out.with_suffix(".partial")
    if tmp == out or tmp.exists() or out.exists():
        raise FileExistsError("Choose an unused output path")
    raw.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(base, tmp)
    db = sqlite3.connect(tmp)
    db.execute("pragma foreign_keys=on")
    db.execute("pragma cache_size=-180000")
    try:
        ingest(db, raw, fetch)
    finally:
        db.close()
    tmp.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for a in ("base", "raw", "out"):
        p.add_argument(a, type=Path)
    p.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    expand(a.base, a.raw, a.out, a.fetch)
