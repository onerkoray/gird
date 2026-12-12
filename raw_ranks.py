"""Check the central result without SQLite, fixed-point encoding, NumPy or ETL code."""

import csv
import hashlib
import json
import sys
from decimal import Decimal
from itertools import combinations
from pathlib import Path


def check(inputs, tables):
    locks = json.loads(Path(__file__).with_name("macro.json").read_text())["files"]
    with (tables / "icp_leave_one_out.csv").open() as f:
        expected = list(csv.DictReader(f))
    with (tables / "icp_balanced.csv").open() as f:
        table = list(csv.DictReader(f))
    keys = {r["iso"] for r in table}
    if len(keys) != 171 or len(table) != 8 * len(keys):
        raise ValueError("Cohort size")
    for category, suffix in [
        ("GDP", ""),
        ("AIC", "_9020000"),
        ("HEALTH", "_9080000"),
        ("EDUCATION", "_9120000"),
    ]:
        data = {}
        for edition in (62, 78, 90):
            p = inputs / f"icp{edition}{suffix}.json"
            buf = p.read_bytes()
            if hashlib.sha256(buf).hexdigest() != locks[p.name]["sha256"]:
                raise ValueError(p)
            for row in json.loads(buf, parse_float=Decimal)["source"]["data"]:
                country, measure, _, time = row["variable"]
                iso = country["id"]
                if (
                    iso not in keys
                    or measure["id"] != "PCAP.PP"
                    or row["value"] is None
                ):
                    continue
                k = edition, int(time["value"]), iso
                if k in data:
                    raise ValueError(k)
                data[k] = Decimal(row["value"])
        for yr, left, right in [(2011, 62, 78), (2017, 78, 90)]:
            rows = [
                r for r in table if r["category"] == category and int(r["yr"]) == yr
            ]
            if {r["iso"] for r in rows} != keys:
                raise ValueError("Different membership")
            for row in rows:
                for ver, col in [(left, "old_ppp_pc"), (right, "new_ppp_pc")]:
                    if abs(data[ver, yr, row["iso"]] - Decimal(row[col])) > Decimal(
                        "0.000001"
                    ):
                        raise ValueError(row)
            counts = {k: [0, 0] for k in keys | {"NONE"}}
            for i, j in combinations(sorted(keys), 2):
                x = data[left, yr, i] - data[left, yr, j]
                y = data[right, yr, i] - data[right, yr, j]
                if x * y == 0:
                    continue
                for k in ("NONE", i, j):
                    counts[k][0] += int(x * y < 0)
                    counts[k][1] += 1
            selected = [
                r
                for r in expected
                if r["category"] == category and int(r["year"]) == yr
            ]
            if {r["omitted"] for r in selected} != counts.keys():
                raise ValueError("Missing sensitivity case")
            for r in selected:
                key = r["omitted"]
                a, b = counts["NONE"]
                if key != "NONE":
                    a -= counts[key][0]
                    b -= counts[key][1]
                if (a, b) != (int(r["reversed_pairs"]), int(r["untied_pairs"])):
                    raise ValueError(r)
            print("PASS", category, yr, *counts["NONE"], len(selected), "samples")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
