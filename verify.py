"""Audit the delivered database, published tables and optional Parquet mirror."""

import csv
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2
from statsmodels.regression.linear_model import OLS
from statsmodels.stats.sandwich_covariance import cov_cluster_2groups

ROOT = Path(__file__).resolve().parent


def check(ok, label):
    if not ok:
        raise ValueError(label)
    print("PASS", label)


def audit(data, parquet=None):
    db = sqlite3.connect(
        (data / "gird.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )

    def rows(q):
        return db.execute(q).fetchall()

    def scalar(q):
        return rows(q)[0][0]

    check(
        scalar("pragma integrity_check") == "ok"
        and not rows("pragma foreign_key_check"),
        "SQLite structure and references",
    )
    check(
        rows("select count(*),count(distinct domain) from catalog") == [(147, 13)],
        "Thirteen domains",
    )
    check(scalar("select count(*) from obs") == 6929788, "Panel size")
    check(
        scalar("select count(*) from obs where vid between 501 and 599") == 696014,
        "Prior expansion cells",
    )
    check(
        scalar(
            "select count(distinct producer) from catalog where channel!='redistribution'"
        )
        == 27,
        "Named source families",
    )
    check(
        scalar(
            "select count(*) from obs join catalog using(series) where channel='redistribution' and vid<800"
        )
        == 973367,
        "Redistribution perimeter",
    )
    check(
        scalar(
            "select count(*) from obs join catalog using(series) where channel='redistribution' and vid between 801 and 999"
        )
        == 506651,
        "WDI redistribution kept for lineage",
    )
    check(
        not rows("select 1 from edges where old_id in (503,543)"),
        "IDS gap and WPP reference date break",
    )
    check(
        not rows("select 1 from obs where vid=523 and m49=716 and yr>=2009"),
        "Duplicate PWT keys excluded",
    )
    check(
        not rows(
            "select 1 from obs o join vintage v on o.vid=v.id where family='IDS' and yr>=cast(period as int)"
        ),
        "No forward debt stocks",
    )
    check(
        not rows(
            "select 1 from obs left join catalog using(series) where domain is null limit 1"
        ),
        "No missing lineage records",
    )
    check(
        rows(
            "select count(distinct producer) from distribution_check where iso='EGY' and yr=2020 and series in ('WPP_U5MR','SH_DYN_MORT','U5MR')"
        )
        == [(2,)],
        "Two named mortality families with shared inputs",
    )
    for r in csv.DictReader(
        (ROOT / "benchmarks/checks.tsv").read_text().splitlines(), delimiter="\t"
    ):
        check(scalar(r["query"]) == int(r["expected"]), r["case"])
    locked = json.loads((ROOT / "releases.json").read_text())
    expected = {"ids": 3, "pwt": 2, "wpp": 1, "vdem": 3, "swiid": 2}
    for r in locked:
        vid = r["id"]
        n, ar, s = rows(
            f"select count(*),count(distinct m49),count(distinct series) from obs where vid={vid}"
        )[0]
        check(
            s == (1 if vid == 521 else expected[r["adapter"]])
            and ar >= 90
            and n >= 600
            and json.loads(
                scalar(
                    f"select info from metadata m join obs o on o.meta=m.id where vid={vid} limit 1"
                )
            )
            == r,
            r["label"] + " release contract",
        )
    from restore import validate

    validate(db)
    check(True, "All 16 table content hashes")
    check(
        scalar("select count(*) from obs where vid between 601 and 699") == 859232,
        "Version 6 additions",
    )
    for r in json.loads((ROOT / "expansion.json").read_text()):
        vid = r["id"]
        n, ar, s = rows(
            f"select count(*),count(distinct m49),count(distinct series) from obs where vid={vid}"
        )[0]
        exp = {"gcp": 1, "edgar": 16, "ucdp": 3, "mpd": 1 if vid == 631 else 2}[
            r["adapter"]
        ]
        metadata = json.loads(
            scalar(
                f"select info from metadata m join obs o on m.id=o.meta where vid={vid} limit 1"
            )
        )
        check(
            n >= 1000 and ar >= 100 and s == exp and metadata == r,
            r["label"] + " release contract",
        )
    check(
        not rows(
            "select * from obs join area using(m49) where vid between 611 and 614 and iso in ('FRA','ESP','ITA','ISR','SDN','CHE')"
        ),
        "No combined geography mapped as single country",
    )
    check(
        not rows(
            "select 1 from edges e join release_clock x on e.old_id=x.vid join release_clock y on e.new_id=y.vid where x.end_date>y.end_date"
        ),
        "Release chronology",
    )
    tab = data / "tables"
    led = pd.read_csv(tab / "edge_coverage.csv")
    check(
        (
            (led.matched + led.added == led.later)
            & (led.matched + led.dropped == led.earlier)
        ).all(),
        "Coverage identities",
    )
    check(
        len(led) == len(led.drop_duplicates(["series", "old_id", "new_id"])),
        "Unique series and edge combinations",
    )
    check(
        scalar(
            "select count(*) from obs o join area using(m49) where o.vid=611 and o.series='EDGAR_CH4_AGRICULTURE' and o.yr=2020"
        )
        > 150,
        "EDGAR reference year",
    )
    check(
        scalar(
            "select count(*) from quality where reason='estimate_outside_reported_range'"
        )
        == 91,
        "Source ranges retained",
    )

    o = pd.read_csv(tab / "weo_orthogonality.csv")
    t = pd.read_csv(tab / "weo_revisions.csv")
    for s, g in o.groupby("series"):
        q = """select m49,yr,cast(v.period as int)-yr h,nano/1e9 x from obs o join vintage v on v.id=o.vid where series=? and m49>0 and v.label like 'F%' order by m49,yr,h"""
        z = pd.read_sql_query(q, db, params=[s]).pivot(
            index=["m49", "yr"], columns="h", values="x"
        )
        b = z[[-2, -1, 0, 1, 2]].dropna()
        for test in g.itertuples():
            x = b[test.h if test.hypothesis == "news" else 2]
            y = b[2] - b[test.h]
            m = OLS(y, np.column_stack((np.ones(len(x)), x))).fit()
            cov = cov_cluster_2groups(
                m,
                *[b.index.get_level_values(i).to_numpy() for i in (0, 1)],
                use_correction=False,
            )[0]
            w = m.params.to_numpy() @ np.linalg.solve(cov, m.params.to_numpy())
            np.testing.assert_allclose(
                [*m.params, np.sqrt(cov[1, 1]), w, chi2.sf(w, 2)],
                [
                    test.intercept,
                    test.slope,
                    test.se_slope,
                    test.wald_chi2,
                    test.p_joint,
                ],
                rtol=1e-7,
                atol=1e-10,
            )
        for r in t[t.series == s].itertuples():
            cohort = b if r.cohort == "balanced" else z[[2, r.h]].dropna()
            y = cohort[2] - cohort[r.h]
            np.testing.assert_allclose(
                [len(y), np.mean(y), np.mean(abs(y))], [r.n, r.MR, r.MAR], rtol=1e-8
            )
        check(len(g) == 8, s + " independent statsmodels checks")
    check(
        scalar("select count(*) from obs where vid between 701 and 799") == 149713,
        "Macro extension size",
    )
    check(
        scalar("select count(*) from obs where vid between 801 and 999") == 2976750,
        "Version 8 extension size",
    )
    check(
        scalar("select count(*) from obs where vid>1000") == 470182,
        "Version 9 extension size",
    )
    check(scalar("select count(*) from edges") == 331, "Edition graph")
    check(scalar("select count(*) from vintage") == 369, "Release records")
    check(
        scalar("select count(*) from obs where series='GEP_GDP'") == 2860,
        "GEP summary selection",
    )
    check(
        scalar("select count(*) from obs where vid between 701 and 716") == 28206,
        "ICP selection",
    )
    check(
        scalar("select count(*) from obs where vid between 721 and 726") == 118647,
        "OECD selection",
    )
    rec = pd.read_csv(tab / "gep_reconciliation.csv")
    check(
        rec.status.value_counts().to_dict()
        == {"exact": 997, "missing_prior": 20, "within_0.1": 3},
        "Printed differences, including unavailable comparators",
    )
    check(
        rec.old_n.isna().equals(rec.status.eq("missing_prior")),
        "No invented early values",
    )
    np.testing.assert_allclose(
        (rec.new_n - rec.old_n) / 1e9 - rec.printed_pp, rec.residual_pp, atol=1e-10
    )
    check(True, "Printed difference residuals")
    icp = pd.read_csv(tab / "icp_pair_detail.csv")
    ok = icp.market_component.notna()
    np.testing.assert_allclose(
        icp.loc[ok, "new_ppp_pc"] - icp.loc[ok, "old_ppp_pc"],
        icp.loc[ok, "market_component"] + icp.loc[ok, "conversion_component"],
        atol=1e-6,
    )
    check(
        ok.sum() == len(icp) - 1,
        "Symmetric accounting split and missing market component",
    )
    detail = pd.read_csv(tab / "growth_direction_detail.csv")
    sample = detail[(detail.yr == 2025) & (detail.start == 2024) & (detail.end == 2026)]
    check(
        len(sample) == 11 and sample.aligned.sum() == 9,
        "Growth cohort signature sensitivity",
    )
    results = pd.read_csv(tab / "icp_leave_one_out.csv")
    check(
        len(results) == 172 * 8
        and (results.loc[results.category == "EDUCATION", "gap_pp"] > 5.5).all(),
        "Balanced education rank gap",
    )
    # Independent SQLite self join using integer comparisons and a common ISO set.
    sample_sql = """with pairs as (
       select series,yr,m49,old_n,new_n from matched
       where series in ('ICP_GDP_PPP_PC','ICP_AIC_PPP_PC','ICP_HEALTH_PPP_PC','ICP_EDUCATION_PPP_PC')
       and yr in (2011,2017) and m49>0),
       cohort as (select m49 from pairs group by m49 having count(*)=8),
       t as (select * from pairs join cohort using(m49))
       select a.series,a.yr,count(*),sum((a.old_n>b.old_n)!=(a.new_n>b.new_n))
       from t a join t b using(series,yr) where a.m49<b.m49 and a.old_n!=b.old_n and a.new_n!=b.new_n group by 1,2"""
    proof = rows(sample_sql)
    check(len(proof) == 8, "Eight independent condition sets")
    for s, y, n, k in proof:
        z = results[
            (results.omitted == "NONE")
            & (results.category == s.split("_")[1])
            & (results.year == y)
        ]
        check(
            len(z) == 1
            and n == z.untied_pairs.iloc[0]
            and k == z.reversed_pairs.iloc[0],
            f"SQL pair ordering {s} {y}",
        )

    if parquet:
        import duckdb

        con = duckdb.connect()
        con.read_parquet(
            str(parquet / "facts" / "**" / "*.parquet"), hive_partitioning=True
        ).create_view("facts")
        q = "select series,count(*),sum(cast(nano as hugeint)),sum(cast(nano as hugeint)*yr),sum(cast(nano as hugeint)*m49),sum(cast(nano as hugeint)*vid) from facts group by series order by series"
        broad = con.sql(q).fetchall()
        carbon = con.sql("""with w as (select iso,yr,max(nano) filter(where vid=601) first_v,
           max(nano) filter(where vid=311) mid_v,max(nano) filter(where vid=313) last_v
           from facts where series='GCP_FOSSIL_CO2' and m49>0 and yr between 2010 and 2020
           group by iso,yr having count(distinct vid)=9)
           select yr,count(*),count(*) filter(where sign(last_v-first_v)<>sign(last_v-mid_v))
           from w where first_v>=1000000000 and least(abs(last_v-first_v),abs(last_v-mid_v))>100000000
           group by yr order by yr""").fetchall()
        study = pd.read_csv(tab / "carbon_years.csv")
        check(
            carbon
            == list(
                study[study.rule == "absolute_0.1_Mt"][
                    ["year", "directional", "opposite"]
                ].itertuples(index=False, name=None)
            ),
            "Independent DuckDB vintage-window results for 11 years",
        )
        check(len(broad) == 147, "Parquet series")
        for s, n, total, ty, ta, tv in broad:
            # Arbitrary precision to avoid overflow on large debt and GDP totals.
            vec = [0] * 5
            for x, y, a, v in db.execute(
                "select nano,yr,m49,vid from obs where series=?", (s,)
            ):
                vec[0] += 1
                vec[1] += x
                vec[2] += x * y
                vec[3] += x * a
                vec[4] += x * v
            if vec != [n, total, ty, ta, tv]:
                raise ValueError(s)
        check(True, "DuckDB and SQLite matched on 147 sets of five integer moments")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
