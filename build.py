"""Build a new research snapshot. Never modify the base database."""

import argparse
import collections
import csv
import hashlib
import importlib
import json
import shutil
import sqlite3
import subprocess
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "c80f964d82e88c24a695570c59341326650c2fe6c8cb63a954e98790a89c4f7d"
NEW = {
    "ids": (
        "debt",
        "WB_IDS",
        "A",
        dict.fromkeys(
            ["DT.DOD.DECT.CD", "DT.DOD.DPPG.CD", "DT.DOD.MLAT.CD"],
            "million_current_USD",
        ),
    ),
    "pwt": (
        "macro",
        "PWT",
        "mixed",
        dict(
            PWT_RGDPCH="legacy_dollars_per_person",
            PWT_RGDPNA="million_national_price_USD",
            PWT_POP="million_people",
        ),
    ),
    "wpp": (
        "population",
        "UN_WPP",
        "C",
        dict(WPP_JAN="million_people", WPP_MID="million_people"),
    ),
    "vdem": (
        "governance",
        "V_DEM",
        "C",
        dict(v2x_polyarchy="index", v2x_libdem="index", v2x_regime="ordinal"),
    ),
    "swiid": (
        "welfare",
        "SWIID",
        "C",
        dict(gini_disp="gini_points", gini_mkt="gini_points"),
    ),
}
ALIASES = dict(
    zip(
        "Bolivia|Brunei|Cape Verde|Congo-Brazzaville|Congo-Kinshasa|Czech Republic|Côte d'Ivoire|Hong Kong|Iran|Korea|Laos|Macedonia|Micronesia|Moldova|Nauru|Netherlands|Palestinian Territories|Russia|St. Kitts and Nevis|St. Lucia|St. Vincent and Grenadines|Swaziland|Syria|São Tomé and Príncipe|Tanzania|Turkey|United Kingdom|United States|Venezuela|Vietnam".split(
            "|"
        ),
        "BOL BRN CPV COG COD CZE CIV HKG IRN KOR LAO MKD FSM MDA NRU NLD PSE RUS KNA LCA VCT SWZ SYR STP TZA TUR GBR USA VEN VNM".split(),
        strict=True,
    )
)


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def acquire(raw, entry, fetch):
    paths = []
    for item in entry["files"]:
        path = raw / item["name"]
        if not path.exists() and fetch:
            tmp = path.with_suffix(path.suffix + ".part")
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "3",
                    "--proto",
                    "=https",
                    item["url"],
                    "-o",
                    str(tmp),
                ],
                check=True,
            )
            if digest(tmp) != item["sha256"]:
                raise ValueError("Unexpected download digest: " + item["name"])
            tmp.replace(path)
        if digest(path) != item["sha256"]:
            raise ValueError("Digest mismatch: " + item["name"])
        paths.append(path)
    return paths


def legacy(f, s):
    if f == "SDG":
        p = {
            "SH_DYN_MORT": "UN_IGME",
            "SH_DYN_NMRT": "UN_IGME",
            "SI_POV_DAY1": "WB_PIP",
        }.get(s, "unassigned")
        domain = (
            "climate"
            if s.startswith(("AG_", "ER_"))
            else "health"
            if s.startswith(("SH_", "SN_"))
            else "macro"
            if s.startswith("NY_")
            else "welfare"
        )
        return (
            domain,
            p,
            {"UN_IGME": "C", "WB_PIP": "B"}.get(p, "unknown"),
            "redistribution",
        )
    if f.startswith("PIP"):
        return "welfare", "WB_PIP", "B", "primary"
    return dict(
        GCP=("climate", "GCP", "D"),
        IGME=("health", "UN_IGME", "C"),
        WEO=("macro", "IMF_WEO", "E"),
        HDRO=("welfare", "UNDP_HDRO", "mixed"),
        MPI=("welfare", "OPHI_UNDP", "B"),
    )[f] + ("primary",)


def validate(f, s, y, x, period):
    d = Decimal(str(x))
    if s not in NEW[f][3] or not d.is_finite() or not 1900 <= y <= int(period[:4]):
        raise ValueError((s, y, x, period))
    if f == "ids" and y >= int(period[:4]):
        raise ValueError("Future debt stock")
    if (
        d < 0
        or (f in ("pwt", "wpp") and not d)
        or (s == "v2x_regime" and d not in range(4))
        or (f == "vdem" and s != "v2x_regime" and d > 1)
        or (f == "swiid" and d > 100)
    ):
        raise ValueError((s, x))
    n = round(d * 10**9)
    if not 0 <= n < 2**63:
        raise ValueError("Out of range")
    return n


def load(db, raw, fetch):
    db.executescript((ROOT / "schema.sql").read_text())
    db.executemany(
        "insert into region values(?,?)",
        csv.reader((ROOT / "regions.csv").read_text().splitlines()),
    )
    for s in [r[0] for r in db.execute("select distinct series from obs")]:
        f, u = db.execute(
            "select family,unit from evidence where series=? limit 1", (s,)
        ).fetchone()
        db.execute(
            "insert into catalog values(?,?,?,?,?,?,?)",
            (
                s,
                *legacy(f, s),
                u or "source_specific",
                "distribution_only" if f == "SDG" else "within_track",
            ),
        )
    geo = {
        iso: m
        for iso, m in db.execute(
            "select iso,m49 from area where m49>0 or iso in ('XKX','TWN')"
        )
    }
    names = dict(
        db.execute("select name,iso from area where m49>0 or iso in ('XKX','TWN')")
    )
    names.update(ALIASES)
    codes = {m: k for k, m in geo.items() if m > 0}
    sig = {}
    for fam, (domain, producer, mechanism, units) in NEW.items():
        for s, u in units.items():
            channel = "package" if fam == "wpp" else "primary"
            policy = (
                "growth_only"
                if s.startswith("PWT_RGDP")
                else "classification"
                if s == "v2x_regime"
                else "within_track"
            )
            db.execute(
                "insert into catalog values(?,?,?,?,?,?,?)",
                (s, domain, producer, mechanism, channel, u, policy),
            )
            sig[s] = db.execute(
                "insert into signature(flags) values(?)",
                (json.dumps(dict(Units=u, Series=s)),),
            ).lastrowid
    seq = collections.Counter()
    for entry in json.loads((ROOT / "releases.json").read_text()):
        vid, f, label, period = [entry[k] for k in ("id", "adapter", "label", "period")]
        paths = acquire(raw, entry, fetch)
        info = entry["files"][0]
        url, sha = info["url"], info["sha256"]
        if len(paths) > 1:
            url = "manifest:releases.json#" + label
            sha = hashlib.sha256(
                "".join(i["sha256"] for i in entry["files"]).encode()
            ).hexdigest()
        db.execute(
            "insert into vintage values(?,?,?,?,?,?)",
            (vid, f.upper(), label, period, url, sha),
        )
        meta = db.execute(
            "insert into metadata(info) values(?)", (json.dumps(entry),)
        ).lastrowid
        track = f.upper()
        if f == "wpp":
            track += "-JAN" if len(paths) == 1 else "-MID"
        if f == "ids" and vid > 503:
            track += "-2021+"
        seq[track] += 1
        db.execute("insert into route values(?,?,?)", (vid, track, seq[track]))
        picked = collections.defaultdict(list)
        dropped = collections.Counter()
        for s, a, y, x, loc in importlib.import_module("adapters." + f).read(
            paths, period
        ):
            iso = (
                codes.get(int(a)) if f == "wpp" else names.get(a) if f == "swiid" else a
            )
            if iso not in geo:
                dropped[s, str(a), "outside_crosswalk"] += 1
                continue
            n = validate(f, s, y, x, period)
            picked[s, iso, y].append((str(x), n, loc))
        rows = []
        for (s, iso, y), values in picked.items():
            if len(values) > 1:
                dropped[s, iso, "duplicate_key"] += len(values)
                db.executemany(
                    "insert into quarantine values(?,?,?,?,?,?)",
                    [(vid, s, iso, y, x, loc) for x, n, loc in values],
                )
                continue
            [(x, n, loc)] = values
            rows.append((s, geo[iso], y, vid, x, n, sig[s], meta, loc, "", ""))
        if len(rows) < 600 or len({r[1] for r in rows}) < 90:
            raise ValueError((label, len(rows)))
        db.executemany("insert into obs values(?,?,?,?,?,?,?,?,?,?,?)", sorted(rows))
        db.executemany(
            "insert into exclusions values(?,?,?,?,?)",
            [(vid, *k, n) for k, n in dropped.items()],
        )
        print(label, len(rows), flush=True)
    db.commit()


def anchor(db, raw, fetch):
    from adapters.un_check import read

    ref = json.loads((ROOT / "validation.json").read_text())
    [path] = acquire(raw, ref, fetch)
    db.executescript((ROOT / "checkpoint.sql").read_text())
    db.execute(
        "insert into reference_source values(?,?,?)",
        ("WPP-2024-Compact", ref["files"][0]["url"], ref["files"][0]["sha256"]),
    )
    expected = {
        (m, y): (iso, n)
        for m, y, iso, n in db.execute(
            "select m49,yr,iso,nano from obs join area using(m49) where series='WPP_JAN' and vid=545"
        )
    }
    for m, iso, y, p, u, loc in read(path):
        if (m, y) not in expected:
            continue
        if expected.pop((m, y)) != (iso, p * 1000):
            raise ValueError(("January population mismatch", iso, y))
        db.execute("insert into un_reference values(?,?,?,?,?)", (m, y, p, u, loc))
    if expected:
        raise ValueError(("Missing reference cells", len(expected), list(expected)[:4]))
    db.commit()


def build(base, raw, out, fetch):
    if digest(base) != BASE:
        raise ValueError("Expected the locked 0.4.0 research.sqlite")
    if out.exists():
        raise FileExistsError(out)
    raw.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".partial")
    if tmp.resolve() == base.resolve():
        raise ValueError("Invalid path")
    shutil.copyfile(base, tmp)
    db = sqlite3.connect(tmp)
    db.execute("pragma foreign_keys=on")
    db.execute("pragma cache_size=-140000")
    try:
        load(db, raw, fetch)
        anchor(db, raw, fetch)
        if (
            db.execute("pragma quick_check").fetchone() != ("ok",)
            or db.execute("pragma foreign_key_check").fetchone()
        ):
            raise ValueError("Integrity check failed")
    finally:
        db.close()
    tmp.rename(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    build(a.base, a.raw, a.out, a.fetch)
