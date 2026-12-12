"""Matched vintage experiments and archive coverage diagnostics."""

import sqlite3
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr


def order_swaps(x, y):
    a, b = np.triu_indices(len(x), 1)
    before = np.sign(x[a] - x[b])
    after = np.sign(y[a] - y[b])
    return int((before * after < 0).sum()), int((before * after != 0).sum())


def classify(x, y, t):
    return np.select(
        [
            (x > t) & (y < -t),
            (x < -t) & (y > t),
            (x > t) & (y > t),
            (x < -t) & (y < -t),
        ],
        ["up_to_down", "down_to_up", "both_up", "both_down"],
        default="near_zero",
    )


def run(db, out):
    out.mkdir(exist_ok=True, parents=True)

    def read(q):
        return pd.read_sql_query(q, db)

    def save(name, frame):
        if frame.empty:
            raise ValueError(name)
        frame.to_csv(
            out / (name + ".csv"),
            index=False,
            lineterminator="\n",
            float_format="%.12g",
            na_rep="NA",
        )

    save(
        "quality_holds",
        read(
            "select q.series,a.iso,q.yr,v.label,q.reason,o.raw,o.lower_raw,o.upper_raw,o.locator from quality q join obs o using(series,m49,yr,vid) join area a using(m49) join vintage v on v.id=q.vid order by q.series,a.iso,q.yr,q.vid"
        ),
    )
    save("source_checks", read("select * from reconciliations order by vid,check_name"))
    save(
        "release_calendar",
        read(
            "select family,label,vid,precision,start_date,end_date from release_clock join vintage on id=vid order by end_date,vid"
        ),
    )
    db.execute("pragma cache_size=-170000")
    # Full keys on each side of an edge. Added and dropped count missing coverage separately.
    totals = read("select vid,series,count(*) as cells from obs group by vid,series")
    edges = read("select * from edges order by track,old_id")
    left = edges.merge(
        totals.rename(columns={"vid": "old_id", "cells": "earlier"}), on="old_id"
    )
    right = edges.merge(
        totals.rename(columns={"vid": "new_id", "cells": "later"}), on="new_id"
    )
    frame = left.merge(right, how="outer", on=["track", "old_id", "new_id", "series"])
    match = read(
        "select old_id,new_id,series,decision,count(*) n from audit_pairs group by 1,2,3,4"
    )
    f = (
        match.pivot(
            index=["old_id", "new_id", "series"], columns="decision", values="n"
        )
        .fillna(0)
        .astype(int)
    )
    f["matched"] = f.sum(axis=1)
    z = frame.merge(
        f.reset_index(), how="left", on=["old_id", "new_id", "series"]
    ).fillna(0)
    for k in z.columns.difference(["track", "series"]):
        z[k] = z[k].astype(int)
    z["added"] = z.later - z.matched
    z["dropped"] = z.earlier - z.matched
    if min(z.added.min(), z.dropped.min()) < 0:
        raise ValueError("Coverage identity failed")
    save("edge_coverage", z.sort_values(["track", "series", "old_id"]))
    t = read(
        "select o.series,iso,yr,vid,nano/1e9 value from obs o join area using(m49) left join quality q using(series,m49,yr,vid) where series in ('PWT_RGDPNA','PWT_POP','MPD_PC_2011','MPD_PC_1990') and yr in (1990,2010) and m49>0 and q.reason is null"
    )

    def wide(s):
        return t[t.series == s].pivot(
            index=["iso", "yr"], columns="vid", values="value"
        )

    v = (
        (wide("PWT_RGDPNA") / wide("PWT_POP"))
        .join(wide("MPD_PC_2011"), how="outer")
        .join(wide("MPD_PC_1990"), how="outer")
    )
    growth = (5 * np.log(v.xs(2010, level="yr") / v.xs(1990, level="yr"))).dropna()
    regions = dict(db.execute("select iso,continent from region"))
    growth["region"] = growth.index.map(regions)
    stats = []
    for r in ["All", "Africa", "Asia"]:
        g = growth if r == "All" else growth[growth.region == r]
        for a, b in [
            (522, 528),
            (631, 634),
            (632, 634),
            (633, 634),
            (522, 631),
            (528, 634),
        ]:
            x, y = g[a], g[b]
            swaps, total = order_swaps(x.to_numpy(), y.to_numpy())
            stats.append(
                [
                    r,
                    a,
                    b,
                    len(g),
                    spearmanr(x, y).statistic,
                    kendalltau(x, y).statistic,
                    swaps,
                    total,
                    swaps / total,
                    (x.rank() - y.rank()).abs().mean(),
                ]
            )
    save("growth_common", growth.sort_index().reset_index())
    save(
        "growth_order",
        pd.DataFrame(
            stats,
            columns="sample first_id second_id n spearman kendall_b reversed comparable_pairs share_reversed mean_abs_move".split(),
        ),
    )
    ids = [
        a[0] for a in db.execute("select vid from route where track='GCP' order by seq")
    ]
    ct = (
        read(
            "select iso,vid,nano/1e9 x from obs join area using(m49) where series='GCP_FOSSIL_CO2' and yr=2020 and m49>0"
        )
        .pivot(index="iso", columns="vid", values="x")
        .reindex(columns=ids)
        .dropna()
    )
    save("carbon_2020_all_vintages", ct.reset_index())
    tests = []
    for floor in [0, 1, 10]:
        sub = ct[ct[601] >= floor].copy()
        for band in [0, 0.1, 1]:
            a = sub[313] - sub[601]
            b = sub[313] - sub[311]
            typ = classify(a, b, band)
            n = (typ != "near_zero").sum()
            flips = np.isin(typ, ["up_to_down", "down_to_up"]).sum()
            tests.append([floor, band, len(sub), n, flips, flips / n if n else np.nan])
            if floor == 1 and band == 0.1:
                y = pd.DataFrame(
                    dict(
                        first_2021=sub[601],
                        first_2024=sub[311],
                        latest=sub[313],
                        long_delta=a,
                        short_delta=b,
                        classification=typ,
                    )
                )
                save("carbon_window_detail", y.sort_index().reset_index())
    save(
        "carbon_window_sensitivity",
        pd.DataFrame(
            tests,
            columns="floor_mt deadband_mt n directional opposite opposite_share_directional".split(),
        ),
    )
    hist = read("""select iso,yr,vid,nano from obs join area using(m49)
        where series='GCP_FOSSIL_CO2' and m49>0 and yr between 2010 and 2020""")
    multi = (
        hist.pivot(index=["iso", "yr"], columns="vid", values="nano")
        .reindex(columns=ids)
        .dropna()
        .astype("int64")
    )
    cross = []
    for year, g in multi.groupby(level="yr"):
        g = g[g[601] >= 10**9]
        long = g[313] - g[601]
        short = g[313] - g[311]
        scale = g[601]
        for name, eps in [
            ("absolute_0.1_Mt", 100000000),
            ("relative_1_percent", scale / 100),
        ]:
            keep = (long.abs() > eps) & (short.abs() > eps)
            rev = ((long > 0) != (short > 0)) & keep
            cross.append(
                [
                    year,
                    name,
                    len(g),
                    int(keep.sum()),
                    int(rev.sum()),
                    rev.sum() / keep.sum(),
                ]
            )
    save(
        "carbon_years",
        pd.DataFrame(cross, columns="year rule n directional opposite share".split()),
    )
    # Repeat with each candidate opening edition rather than a chosen pair.
    cases = []
    for a, b in combinations(ids[:-1], 2):
        t = ct[ct[601] >= 1]
        cls = classify(t[313] - t[a], t[313] - t[b], 0.1)
        cases.append(
            [
                a,
                b,
                len(t),
                sum(cls != "near_zero"),
                sum(np.isin(cls, ["up_to_down", "down_to_up"])),
            ]
        )
    save(
        "carbon_all_windows",
        pd.DataFrame(
            cases, columns="first_id second_id n directional opposite".split()
        ),
    )
    save(
        "ucdp_coverage",
        read(
            """select o.series,v.label,count(*) n,sum(o.nano=0) explicit_zero,count(q.reason) held,count(distinct o.m49) areas from obs o join vintage v on v.id=o.vid left join quality q using(series,m49,yr,vid) where v.family='UCDP' group by 1,2 order by 1,2"""
        ),
    )
    save(
        "edgar_2020",
        read(
            """select series,old_id,new_id,count(*) matched,sum(old_n!=new_n) changed,avg((new_n-old_n)/1e9) mr,avg(abs(new_n-old_n)/1e9) mar from eligible where series like 'EDGAR_%' and yr=2020 group by 1,2,3 order by 1,2"""
        ),
    )


if __name__ == "__main__":
    run(
        sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True),
        Path(sys.argv[2]),
    )
