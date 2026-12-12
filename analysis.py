"""Regenerate the descriptive benchmarks and orthogonality diagnostics."""

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2, kendalltau, spearmanr


def split_ratio(c0, c1, p0, p1):
    if np.any(np.asarray(p0) <= 0) or np.any(np.asarray(p1) <= 0):
        raise ValueError("Invalid denominator")
    return (c1 - c0) * (1 / p0 + 1 / p1) / 2, (c1 + c0) * (1 / p1 - 1 / p0) / 2


def diagnostic(x, r, areas, years):
    """OLS with two-way cluster sandwich, including one observation per intersection."""
    X = np.column_stack((np.ones(len(x)), x))
    inv = np.linalg.inv(X.T @ X)
    b = np.linalg.lstsq(X, r, rcond=None)[0]
    scores = X * (r - X @ b)[:, None]

    def meat(groups):
        codes, levels = pd.factorize(groups)
        a = np.zeros((len(levels), 2))
        np.add.at(a, codes, scores)
        return a.T @ a

    cov = inv @ (meat(areas) + meat(years) - scores.T @ scores) @ inv
    if np.linalg.eigvalsh(cov).min() <= 0:
        return [*b, np.nan, np.nan, np.nan, "indefinite"]
    w = b @ np.linalg.solve(cov, b)
    return [*b, np.sqrt(cov[1, 1]), w, chi2.sf(w, 2), "ok"]


def ranks(frame, old, new):
    a, b = frame[old], frame[new]
    ra, rb = [x.rank(ascending=False, method="average") for x in [a, b]]
    return [
        len(a),
        kendalltau(a, b, variant="b").statistic,
        spearmanr(a, b).statistic,
        (ra - rb).abs().mean(),
        (ra - rb).abs().max(),
    ]


def run(db, out):
    out.mkdir(exist_ok=True, parents=True)

    def read(q):
        return pd.read_sql_query(q, db)

    def save(name, data, cols=None):
        t = pd.DataFrame(data, columns=cols.split()) if cols else data
        if not len(t):
            raise ValueError(name)
        t.to_csv(
            out / (name + ".csv"),
            index=False,
            float_format="%.12g",
            na_rep="NA",
            lineterminator="\n",
        )

    def panel(series, where):
        return read(
            f"""select iso,yr,vid,nano/1e9 x from obs join area using(m49) where m49>0 and series='{series}' and ({where}) order by iso,yr,vid"""
        ).pivot(index=["iso", "yr"], columns="vid", values="x")

    save(
        "coverage",
        read(
            """select c.*,count(*) n,count(distinct m49) areas,min(yr) first_year,max(yr) last_year,count(distinct vid) releases from obs o join catalog c using(series) group by series order by domain,series"""
        ),
    )
    save(
        "releases",
        read(
            """select v.*,r.track,r.seq,count(o.series) observations from vintage v join route r on r.vid=v.id left join obs o on o.vid=v.id group by v.id order by v.id"""
        ),
    )
    for table in ["quarantine", "exclusions"]:
        save(table, read(f"select * from {table} order by 1,2,3,4"))
    geo = read("select * from region").set_index("iso").continent
    debt = panel(
        "DT.DOD.DECT.CD", "yr between 2015 and 2019 and vid between 502 and 509"
    )
    debt = debt.loc[debt.index.get_level_values("iso").map(geo) == "Africa"]
    detail = []
    for y, g in debt.groupby(level="yr"):
        first = max(502, 502 + y - 2017)
        t = g[[first, 509]].dropna().copy()
        t.columns = ["early_musd", "late_musd"]
        t["early_id"] = first
        t["late_id"] = 509
        t["revision_musd"] = t.late_musd - t.early_musd
        detail.append(t.reset_index())
    d = pd.concat(detail, ignore_index=True)
    save("ids_africa", d)
    save(
        "ids_by_year",
        d.groupby(["yr", "early_id", "late_id"])
        .agg(
            n=("iso", "size"),
            early_musd=("early_musd", "sum"),
            late_musd=("late_musd", "sum"),
            revision_musd=("revision_musd", "sum"),
            up=("revision_musd", lambda x: sum(x > 0)),
            down=("revision_musd", lambda x: sum(x < 0)),
            zero_baselines=("early_musd", lambda x: sum(x == 0)),
        )
        .reset_index(),
    )
    common = set.intersection(*(set(g.iso) for _, g in d.groupby("yr")))
    robust = []
    for y, g in d.groupby("yr"):
        for name, sample in [
            ("common_five_years", g[g.iso.isin(common)]),
            ("omit_largest_abs", g.drop(g.revision_musd.abs().idxmax())),
        ]:
            robust.append(
                [
                    y,
                    name,
                    len(sample),
                    sample.revision_musd.sum(),
                    sample.revision_musd.median(),
                    (sample.revision_musd > 0).mean(),
                ]
            )
    save("ids_sensitivity", robust, "year sample n net_musd median_musd share_up")
    refs = read(
        """select a.iso,u.yr,u.u5_nano/1e9 wpp_2024,o.nano/1e9 igme_2023,(u.u5_nano-o.nano)/1e9 difference from un_reference u join area a using(m49) join obs o using(m49,yr) where o.series='U5MR' and o.vid=220 and u.yr=2020 order by a.iso"""
    )
    save("shared_input_comparison", refs)
    # Estimate growth inside each edition. Keep positive matched endpoints throughout.
    gd = panel("PWT_RGDPNA", "yr in (1990,2010)")
    pop = panel("PWT_POP", "yr in (1990,2010)")
    pc = (gd / pop).dropna()
    growth = 5 * np.log(pc.xs(2010, level="yr") / pc.xs(1990, level="yr"))
    growth = growth.dropna()
    growth["region"] = growth.index.map(geo)
    metrics = []
    for region in ["Africa", "Asia"]:
        g = growth[growth.region == region].copy()
        for i in range(522, 528):
            metrics.append([region, i, i + 1, *ranks(g, i, i + 1)])
        metrics.append([region, 522, 528, *ranks(g, 522, 528)])
        g["rank_8"] = g[522].rank(ascending=False)
        g["rank_11"] = g[528].rank(ascending=False)
        g["absolute_move"] = (g.rank_8 - g.rank_11).abs()
        save(
            "growth_" + region.lower(),
            g.sort_values(
                ["absolute_move", "iso"], ascending=[False, True]
            ).reset_index(),
        )
    save(
        "pwt_ranks",
        metrics,
        "region early_id late_id n tau_b rho mean_abs_rank_move max_abs_rank_move",
    )
    churn = []
    for s, first, last in [
        ("v2x_polyarchy", 551, 557),
        ("gini_disp", 571, 586),
        ("v2x_regime", 551, 557),
    ]:
        wide = panel(s, "yr=2015")
        for a, b in [(i, i + 1) for i in range(first, last)] + [(first, last)]:
            t = wide[[a, b]].dropna()
            churn.append(
                [
                    s,
                    2015,
                    a,
                    b,
                    *ranks(t, a, b),
                    (t[a] != t[b]).mean() if s == "v2x_regime" else np.nan,
                ]
            )
    save(
        "ranking_and_churn",
        churn,
        "series year early_id late_id n tau_b rho mean_abs_rank_move max_abs_rank_move share_changed_class",
    )
    co = panel("GCP_FOSSIL_CO2", "yr<=2023 and vid in (311,312,313)").dropna()
    china = co.loc["CHN"].copy()
    china["delta_mtco2"] = china[313] - china[311]
    save("china_fossil", china.reset_index())
    people = panel("WPP_JAN", "yr<=2021").dropna()
    t = co.join(people, how="inner")
    t["delta_tonnes_per_person"] = t[313] / t[545] - t[311] / t[544]
    t["numerator"], t["denominator"] = split_ratio(t[311], t[313], t[544], t[545])
    np.testing.assert_allclose(
        t.delta_tonnes_per_person, t.numerator + t.denominator, atol=1e-11
    )
    save("carbon_population_scenario", t.reset_index())
    save(
        "poverty_world",
        read(
            """select a.period,a.yr,a.value pct_2017_215,b.value pct_2021_300,b.value-a.value gap_pp from evidence a join evidence b on a.period=b.period and a.iso=b.iso and a.yr=b.yr where a.series='PIP_GROUP_2017' and b.series='PIP_GROUP_2021' and a.iso='WLD' and a.yr=2022 order by 1"""
        ),
    )
    save(
        "mortality_2020",
        read("select * from mortality where yr=2020 order by series,iso"),
    )
    save(
        "mortality_transitions",
        read(
            """select series,old_id,new_id,yr,count(*) n,sum(crossed) crossings,sum(crossed*disjoint) separated,sum(crossed)*1.0/count(*) share from mortality_history where yr>=1990 group by 1,2,3,4 order by 1,2,3,4"""
        ),
    )
    # Conservative as-of dates for month-only releases. Use all historical country values together.
    a = panel("U5MR", "yr=2020").droplevel("yr")
    b = panel("SH_DYN_MORT", "yr=2020").droplevel("yr")
    dates = dict(db.execute("select id,period from vintage"))
    lag = []
    for i in b:
        matches = []
        for j in a:
            if dates[j].ljust(10, "-")[:7] >= dates[i][:7]:
                continue
            z = pd.concat([a[j], b[i]], axis=1).dropna()
            if len(z) < 80:
                continue
            diff = (z[j] - z[i]).abs()
            matches.append((j, len(z), (diff <= 0.050001).mean(), diff.median()))
        if not matches:
            continue
        latest = max(x[0] for x in matches)
        best = max(matches, key=lambda v: (v[2], -v[3], v[0]))
        runner = sorted([v[2] for v in matches], reverse=True)
        gap = runner[0] - runner[1] if len(runner) > 1 else 0
        status = "ambiguous"
        if best[2] >= 0.90 and gap >= 0.10:
            status = "latest_consistent" if best[0] == latest else "older_consistent"
        lag.append([i, dates[i], latest, *best, gap, status])
    save(
        "mortality_lineage",
        lag,
        "sdg_id period latest_prior_igme best_igme n share_within_005 median_abs_gap margin status",
    )
    stats = []
    tests = []
    for s in ["ngdp_rpch", "pcpi_pch", "bca_gdp_bp6"]:
        z = read(
            f"""select m49,yr,cast(period as int)-yr h,nano/1e9 x from obs o join vintage v on o.vid=v.id where o.series='{s}' and m49>0 and label like 'F%' order by m49,yr,h"""
        )
        t = z.pivot(index=["m49", "yr"], columns="h", values="x")
        bal = t[[-2, -1, 0, 1, 2]].dropna()
        for h in [-2, -1, 0, 1]:
            for cohort, data in [("balanced", bal), ("pairwise", t[[h, 2]].dropna())]:
                r = data[2] - data[h]
                areas, years = [data.index.get_level_values(i) for i in [0, 1]]
                stats.append(
                    [
                        s,
                        h,
                        2,
                        cohort,
                        len(r),
                        areas.nunique(),
                        years.min(),
                        years.max(),
                        r.mean(),
                        r.abs().mean(),
                        r.median(),
                        r.abs().quantile(0.95),
                    ]
                )
                if cohort == "balanced":
                    for ref, k in [("news", h), ("noise", 2)]:
                        tests.append(
                            [
                                s,
                                h,
                                ref,
                                len(r),
                                areas.nunique(),
                                years.nunique(),
                                *diagnostic(
                                    data[k].to_numpy(), r.to_numpy(), areas, years
                                ),
                            ]
                        )
    save(
        "weo_revisions",
        stats,
        "series h target cohort n economies min_t max_t MR MAR median p95_abs",
    )
    res = pd.DataFrame(
        tests,
        columns="series h hypothesis n economies years intercept slope se_slope wald_chi2 p_joint status".split(),
    )
    res["p_bonferroni"] = (res.p_joint * len(res)).clip(upper=1)
    save("weo_orthogonality", res)


if __name__ == "__main__":
    run(
        sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True),
        Path(sys.argv[2]),
    )
