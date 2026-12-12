"""Run end-to-end tests against the executable and the data release."""

import csv
import subprocess
import sys
from pathlib import Path


def test(bin, db):
    def run(*args):
        cmd = [str(bin.resolve()), "--db", str(db.resolve()), *args]
        text = subprocess.run(
            cmd, check=True, capture_output=True, text=True, encoding="utf-8"
        ).stdout
        return list(csv.DictReader(text.splitlines(), delimiter="\t"))

    def require(expr, msg):
        if not expr:
            raise ValueError(msg)
        print("PASS", msg)

    for domain in "population macro debt governance climate welfare health".split():
        t = run("explore", "--domain", domain, "--top-revisions", "4")
        require(
            len(t) == 4
            and all(
                abs(float(a["delta"])) >= abs(float(b["delta"]))
                for a, b in zip(t, t[1:])
            ),
            domain + " ranking",
        )
    c = ("GCP_FOSSIL_CO2", "CHN", "2020")
    h = run("history", *c)
    require(
        len(h) == 9 and all(a["period"] < b["period"] for a, b in zip(h, h[1:])),
        "GCP publication order",
    )
    for day, key in [
        ("2023-11-20", "GCB2023v28"),
        ("2023-11-21", "GCB2023v36"),
        ("2024-01-24", "GCB2023v43"),
    ]:
        require(run("as-of", *c, day)[0]["label"] == key, "Cutoff " + day)
    require(
        run("as-of", "DT.DOD.DECT.CD", "ZMB", "2019", "2019-12-31")[0]["status"]
        == "missing",
        "No silent substitution",
    )
    require(
        run("as-of", "ngdp_rpch", "EGY", "2020", "2020-07-01")[0]["label"] == "F2019",
        "Year-only conservative date",
    )
    require(
        list(run("triangle", *c)[0])[1:] == [r["label"] for r in h],
        "Chronological triangle",
    )
    require(
        len(set(r["producer"] for r in run("compare-producers", "mortality", "EGY")))
        == 2,
        "Mortality lineage",
    )
    require(
        run("as-of", "MPD_PC_2011", "ARE", "1991", "2021-01-01")[0]["status"]
        == "zero_output_per_person",
        "Held value visible",
    )
    require(
        len(run("explore", "--domain", "governance", "--series", "UCDP_SB")) == 20,
        "Country-year estimates",
    )

    require(
        len(
            set(
                r["producer"] for r in run("compare-producers", "growth", "USA", "2025")
            )
        )
        == 3,
        "Three growth sources",
    )
    require(
        run("as-of", "EO_GDPV_ANNPCT", "USA", "2025", "2024-05-30")[0]["label"]
        == "EO-114",
        "EO month cutoff",
    )
    require(
        run("as-of", "EO_GDPV_ANNPCT", "USA", "2025", "2024-05-31")[0]["label"]
        == "EO-115",
        "EO month endpoint",
    )
    require(
        len(run("revisions", "ICP_GDP_PPP_PC", "CHN", "2017")) == 1,
        "No cross-year benchmark substitution",
    )
    require(
        run("revisions", "ICP_GDP_PPP", "CHN", "2017")[0]["decision"]
        == "currency_review",
        "Parity screening",
    )
    require(
        all(
            x["decision"] == "special_or_aggregate"
            for x in run("revisions", "GEP_GDP", "WLD", "2020")
        ),
        "World kept outside country statistics",
    )
    require(
        any(
            x["decision"] == "forecast_or_current"
            for x in run("revisions", "GEP_GDP", "USA", "2020")
        ),
        "Separate forecast revisions",
    )


if __name__ == "__main__":
    test(*map(Path, sys.argv[1:]))
