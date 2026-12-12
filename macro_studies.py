"""Reconcile printed forecast changes and measure same-year benchmark sensitivity."""

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr
from studies import order_swaps


def split_level(x, y, a, b):
    """Symmetric split of y - x with positive market-rate levels a and b."""
    if np.any(a <= 0) or np.any(b <= 0):
        raise ValueError("Positive market levels required")
    return (b - a) * (x / a + y / b) / 2, (y / b - x / a) * (a + b) / 2


def sensitivity(frame):
    # The intersection spans all four categories in both benchmark years.
    if frame.duplicated(["iso", "yr", "category"]).any():
        raise ValueError("Duplicate category benchmark")
    grouped = frame.groupby("iso").size()
    keep = grouped[grouped == 8].index
    if len(keep) < 4:
        raise ValueError("Balanced cohort too small")
    balanced = frame[frame.iso.isin(keep)].copy()
    records = []
    for (year, cat), group in balanced.groupby(["yr", "category"]):
        g = group.sort_values("iso")
        x, y = g.old_ppp_pc.to_numpy(), g.new_ppp_pc.to_numpy()
        for idx, iso in enumerate(["NONE", *g.iso], -1):
            a, b = (x, y) if idx < 0 else (np.delete(x, idx), np.delete(y, idx))
            r, d = order_swaps(a, b)
            records.append([year, cat, iso, len(a), r, d, r / d])
    res = pd.DataFrame(
        records,
        columns="year category omitted n reversed_pairs untied_pairs share".split(),
    )
    base = res[res.category == "GDP"][["year", "omitted", "share"]].rename(
        columns={"share": "gdp_share"}
    )
    res = res.merge(base, on=["year", "omitted"], validate="many_to_one")
    res["gap_pp"] = 100 * (res.share - res.gdp_share)
    return res, balanced[["iso", "category", "yr", "old_ppp_pc", "new_ppp_pc"]]


def run(db, out):
    out.mkdir(exist_ok=True, parents=True)

    def save(name, t):
        t.to_csv(
            out / (name + ".csv"),
            index=False,
            float_format="%.12g",
            lineterminator="\n",
        )

    def read(q):
        return pd.read_sql_query(q, db)

    z = read("""select a.iso,o.yr,l.label earlier,v.label later,p.nano old_n,o.nano new_n,
 json_extract(m.info,'$.published_delta') printed_pp,p.locator old_row,o.locator new_row
 from obs o join area a using(m49) join metadata m on m.id=o.meta join vintage v on v.id=o.vid
 join edges e on e.new_id=o.vid join vintage l on l.id=e.old_id
 left join obs p on (p.series,p.m49,p.yr,p.vid)=(o.series,o.m49,o.yr,e.old_id)
 where o.series='GEP_GDP' and json_extract(m.info,'$.published_delta') is not null order by o.vid,a.iso,o.yr""")
    z["computed_pp"] = (z.new_n - z.old_n) / 1e9
    z["residual_pp"] = (z.computed_pp - z.printed_pp.astype(float)).round(8)
    z["status"] = np.select(
        [z.old_n.isna(), z.residual_pp == 0, z.residual_pp.abs() <= 0.1],
        ["missing_prior", "exact", "within_0.1"],
        "review",
    )
    save("gep_reconciliation", z)
    save("gep_exceptions", z[z.status != "exact"])
    print(z.status.value_counts())
    # All overlapping GDP, consumption, health and education benchmarks.
    blocks = []
    ranks = []
    for cat in ["GDP", "AIC", "HEALTH", "EDUCATION"]:

        def get(tag):
            return read(
                f"""select iso,yr,old_id,new_id,old_n/1e9 as old_{tag}, new_n/1e9 as new_{tag} from eligible join area using(m49) where series='ICP_{cat}_{tag.upper()}' order by yr,iso"""
            )

        t = get("ppp_pc")
        t["category"] = cat
        t = t.merge(
            get("usd_pc"),
            on=["iso", "yr", "old_id", "new_id"],
            how="left",
            validate="one_to_one",
        )
        x, y = t.old_ppp_pc, t.new_ppp_pc
        t["revision_pct"] = 100 * (y / x - 1)
        t["market_component"], t["conversion_component"] = split_level(
            x, y, t.old_usd_pc, t.new_usd_pc
        )
        t["residual"] = y - x - t.market_component - t.conversion_component
        t["old_rank"] = t.groupby("yr").old_ppp_pc.rank(ascending=False)
        t["new_rank"] = t.groupby("yr").new_ppp_pc.rank(ascending=False)
        blocks.append(t)
        for yr, g in t.groupby("yr"):
            a, b = g.old_ppp_pc, g.new_ppp_pc
            n, d = order_swaps(a.to_numpy(), b.to_numpy())
            ranks.append(
                [
                    cat,
                    yr,
                    len(g),
                    g.residual.count(),
                    g.revision_pct.abs().median(),
                    int((g.revision_pct.abs() >= 5).sum()),
                    kendalltau(a, b).statistic,
                    spearmanr(a, b).statistic,
                    n,
                    d,
                    n / d,
                ]
            )
    save("icp_pair_detail", pd.concat(blocks))
    results, cohort = sensitivity(pd.concat(blocks))
    save("icp_balanced", cohort)
    save("icp_leave_one_out", results)
    save(
        "icp_rank_changes",
        pd.DataFrame(
            ranks,
            columns="category year n decomposed median_absolute_pct at_least_5pct tau_b rho reversed_pairs untied_pairs reversal_share".split(),
        ),
    )
    # Hold target year and both comparison periods fixed across the three providers.
    g = read("""select a.iso,o.yr,v.label,o.nano,o.sig from obs o join vintage v on v.id=o.vid join area a using(m49)
 left join quality q using(series,vid,yr,m49)
 where o.series in ('ngdp_rpch','EO_GDPV_ANNPCT','GEP_GDP') and o.m49>0 and q.reason is null and o.yr between 2024 and 2026 and cast(v.period as int) between 2024 and 2026""")
    vals = g.pivot(index=["iso", "yr"], columns="label", values="nano")
    sigs = g.pivot(index=["iso", "yr"], columns="label", values="sig")
    detail = []
    summary = []
    for start, end in [(2024, 2025), (2025, 2026), (2024, 2026)]:
        t = pd.DataFrame(index=vals.index)
        t["start"] = start
        t["end"] = end
        for src, fmt in [
            ("weo", lambda y: f"S{y}"),
            ("eo", lambda y: f"EO-{115 + (y - 2024) * 2}"),
            ("gep", lambda y: f"GEP-{y}-06"),
        ]:
            earlier, later = fmt(start), fmt(end)
            t[src + "_old"] = vals[earlier] / 1e9
            t[src + "_new"] = vals[later] / 1e9
            t[src + "_pp"] = (vals[later] - vals[earlier]) / 1e9
            t[src + "_aligned"] = sigs[earlier] == sigs[later]
        t = t.dropna().reset_index()
        t["aligned"] = t.weo_aligned & t.eo_aligned & t.gep_aligned
        detail.append(t)
        for year, u in t.groupby("yr"):
            for rule, v in [("matched", u), ("aligned", u[u.aligned])]:
                delta = v[["weo_pp", "eo_pp", "gep_pp"]]
                for eps in [0, 0.1, 0.25]:
                    directional = delta.abs().min(axis=1) > eps
                    agree = (delta.min(axis=1) > eps) | (delta.max(axis=1) < -eps)
                    summary.append(
                        [
                            year,
                            start,
                            end,
                            rule,
                            eps,
                            len(v),
                            int(directional.sum()),
                            int(agree.sum()),
                            int((directional & ~agree).sum()),
                            len(v) - int(directional.sum()),
                        ]
                    )
    save("growth_direction_detail", pd.concat(detail))
    save(
        "growth_direction_sensitivity",
        pd.DataFrame(
            summary,
            columns="target start end rule threshold_pp matched directional agree mixed indeterminate".split(),
        ),
    )
    h = read("""select series,old_id,new_id,cast(v.period as int)-e.yr horizon,(new_n-old_n)/1e9 delta
 from audit_pairs e join vintage v on v.id=e.old_id where e.track in ('GEP','OECD') and hard_match=1 and e.m49>0 and decision!='quality_hold'""")
    h["absolute"] = h.delta.abs()
    save(
        "outlook_horizons",
        h.groupby(["series", "old_id", "new_id", "horizon"], as_index=False).agg(
            n=("delta", "size"),
            mean_revision=("delta", "mean"),
            mar=("absolute", "mean"),
        ),
    )


if __name__ == "__main__":
    run(
        sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True),
        Path(sys.argv[2]),
    )
