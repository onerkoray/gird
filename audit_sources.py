"""Re-read selected benchmark cells via alternate code paths. No imports from the production ETL."""

import csv
import hashlib
import io
import json
import math
import re
import sqlite3
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from python_calamine import CalamineWorkbook


def run(db, raw, out):
    lock = {r[0]: r[1] for r in db.execute("select id,sha256 from vintage")}
    geo = dict(db.execute("select iso,m49 from area where m49>0"))
    result = []

    def source(vid, name):
        p = raw / name
        with p.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != lock[vid]:
                raise ValueError(name)
        return p

    def compare(v, series, ref, where, eps=5.1e-10):
        z = {
            (iso, y): n / 1e9
            for iso, y, n in db.execute(
                f"select iso,yr,nano from obs join area using(m49) where vid=? and series=? and ({where})",
                (v, series),
            )
        }
        if not z or z.keys() != ref.keys():
            raise ValueError(
                (v, series, len(z), len(ref), list(z.keys() ^ ref.keys())[:3])
            )
        delta = max(abs(x - ref[k]) for k, x in z.items())
        if delta > eps or not math.isfinite(delta):
            raise ValueError((v, series, delta))
        result.append([v, series, len(z), delta, eps])

    for v in (502, 503, 504, 509):
        item = next(
            e
            for e in json.loads((Path(__file__).parent / "releases.json").read_text())
            if e["id"] == v
        )
        p = source(v, item["files"][0]["name"])
        z = zipfile.ZipFile(p)
        if p.suffix == ".zip":
            z = zipfile.ZipFile(io.BytesIO(z.read(z.namelist()[0])))
        shared = [
            "".join(a.itertext())
            for a in ElementTree.fromstring(z.read("xl/sharedStrings.xml"))
        ]
        token = b"<v>" + str(shared.index("DT.DOD.DECT.CD")).encode() + b"</v>"
        rows = z.read("xl/worksheets/sheet1.xml").split(b"</row>")

        def cells(s):
            root = ElementTree.fromstring(
                s[s.index(b"<row") :].replace(b"x14ac:", b"") + b"</row>"
            )
            t = {}
            for idx, cell in enumerate(root, 1):
                c = cell.get("r") or get_column_letter(idx)
                if not c:
                    continue
                x = cell.findtext("v")
                if x:
                    t[re.sub("[0-9]", "", c)] = (
                        shared[int(x)] if cell.get("t") == "s" else x
                    )
            return t

        h = cells(rows[0])
        yrs = {
            k: int(float(x))
            for k, x in h.items()
            if x.split(".")[0] in {"2015", "2016", "2017", "2018", "2019"}
        }
        ref = {}
        for row in rows[1:]:
            if token not in row:
                continue
            a = cells(row)
            if (
                a.get("B") not in geo
                or "DT.DOD.DECT.CD" not in a.values()
                or ("F" in h and h["F"] == "Series Code" and a["D"] != "WLD")
            ):
                continue
            for k, y in yrs.items():
                if (
                    k in a
                    and a[k] not in ("..", "")
                    and y <= min(int(item["period"][:4]) - 1, 2019)
                ):
                    ref[a["B"], y] = float(a[k]) / 1e6
        del rows
        compare(v, "DT.DOD.DECT.CD", ref, "yr between 2015 and 2019 and m49>0", 2e-9)
    for v, suffix in enumerate(["80", "81", "90", "91", "100", "1001", "110"], 522):
        ws = load_workbook(
            source(v, "pwt" + suffix + ".xlsx"), read_only=True, data_only=True
        )["Data"]
        ws.reset_dimensions()
        rows = ws.values
        headers = next(rows)
        vals = {k: {} for k in ["pop", "rgdpna"]}
        for row in rows:
            if not row or row[0] not in geo or row[3] not in (1990, 2010):
                continue
            if v == 523 and row[0] == "ZWE" and row[3] == 2010:
                continue
            for k, d in vals.items():
                j = headers.index(k)
                if len(row) > j and isinstance(row[j], (int, float)):
                    d[row[0], row[3]] = row[j]
        for k, d in vals.items():
            compare(v, "PWT_" + k.upper(), d, "yr in (1990,2010) and m49>0", 1e-8)
    for v, n in [(221, "2024"), (222, "2025-1")]:
        w = CalamineWorkbook.from_path(
            str(source(v, "Under-five_Mortality_Rates_" + n + ".xlsx"))
        )
        rows = w.get_sheet_by_index(0).to_python()
        h = next(i for i, a in enumerate(rows) if "2020.5" in a)
        idx = rows[h].index("2020.5")
        ref = {
            ("XKX" if r[0] == "RKS" else r[0], 2020): r[idx]
            for r in rows[h + 1 :]
            if r[6] == "Median" and r[idx] != ""
        }
        compare(v, "U5MR", ref, "yr=2020")
    for v in [311, 312, 313]:
        with source(v, "gcb" + str(v - 287) + ".csv").open(encoding="utf-8-sig") as f:
            ref = {
                ("CHN", int(r["Year"])): float(r["Total"])
                for r in csv.DictReader(f)
                if r["ISO 3166-1 alpha-3"] == "CHN" and 1990 <= int(r["Year"]) <= 2023
            }
        compare(v, "GCP_FOSSIL_CO2", ref, "iso='CHN' and yr<=2023")
    for v, lab in db.execute("select id,label from vintage where family='PIP_GROUP'"):
        g = json.loads(source(v, lab + ".json").read_text())
        ref = {
            ("WLD", 2022): r["headcount"] * 100
            for r in g
            if r["region_code"] == "WLD" and r["reporting_year"] == 2022
        }
        compare(v, "PIP_GROUP_" + lab.split("_")[2], ref, "iso='WLD' and yr=2022")
    weo = CalamineWorkbook.from_path(str(source(101, "WEOhistorical.xlsx")))
    for s in ["ngdp_rpch", "pcpi_pch", "bca_gdp_bp6"]:
        rows = weo.get_sheet_by_name(s).iter_rows()
        h = next(rows)
        fall = {
            i: {} for i, col in enumerate(h) if col.startswith("F") and col.endswith(s)
        }
        for r in rows:
            if r[2] not in geo:
                continue
            for i, d in fall.items():
                if isinstance(r[i], (int, float)):
                    d[r[2], int(r[3])] = r[i]
        for i, d in fall.items():
            compare(102 + (int(h[i][1:5]) - 1990) * 2, s, d, "m49>0", 1e-8)
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["vid", "series", "verified_cells", "max_absolute_error", "tolerance"]
        )
        w.writerows(result)
    print(len(result), sum(r[2] for r in result))


if __name__ == "__main__":
    run(
        sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True),
        Path(sys.argv[2]),
        Path(sys.argv[3]),
    )
