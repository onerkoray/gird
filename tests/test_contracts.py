import json
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from adapters import ids, pwt, swiid, vdem, wpp
from analysis import split_ratio
from build import ROOT, acquire, validate


class Contracts(unittest.TestCase):
    def test_ids(self):
        rows = [
            [
                "Country Code",
                "Counterpart-Area Code",
                "Name",
                "Series Code",
                "2017",
                "2018",
                "2019",
            ],
            [" ZMB ", "WLD", "Debt current US$", "DT.DOD.DECT.CD", 1234567, "", 9],
            ["ZMB", "FRA", "Debt current US$", "DT.DOD.DECT.CD", 5, 6, 7],
        ]
        with patch.object(ids, "sheet", return_value=iter(rows)):
            self.assertEqual(
                list(ids.read([None], "2019")),
                [("DT.DOD.DECT.CD", "ZMB", 2017, Decimal("1.234567"), "Data!R2C5")],
            )

    def test_wrong_currency(self):
        with patch.object(
            ids,
            "sheet",
            return_value=iter(
                [
                    ["Country Code", "Name", "Indicator Code", "2017"],
                    ["ZMB", "Debt EUR", "DT.DOD.DECT.CD", 1],
                ]
            ),
        ):
            with self.assertRaises(ValueError):
                list(ids.read([None], "2018"))

    def test_pwt(self):
        with patch.object(
            pwt,
            "sheet",
            return_value=iter(
                [["countrycode", "year", "pop", "rgdpna"], ["GHA", 1990, 10, 250]]
            ),
        ):
            self.assertEqual(
                [v[0] for v in pwt.read([Path("x.xlsx")], "2013")],
                ["PWT_RGDPNA", "PWT_POP"],
            )

    def test_wpp(self):
        with TemporaryDirectory() as d:
            files = [Path(d) / (s + ".txt") for s in ["M", "F"]]
            for p in files:
                p.write_text(
                    "country_code\tage\t2015\n"
                    + "".join(f"818\t{age}\t1\n" for age in range(21))
                )
            self.assertEqual(list(wpp.read(files, "2015"))[0][3], Decimal("0.042"))
            files[1].write_text("country_code\tage\t2015\n818\t0\t1\n")
            with self.assertRaises(ValueError):
                list(wpp.read(files, "2015"))

    def test_vdem(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "test.zip"
            with ZipFile(path, "w") as z:
                z.writestr(
                    "v.csv",
                    "country_text_id,year,v2x_polyarchy,v2x_libdem,v2x_regime\nEGY,1989,0.2,0.3,1\nEGY,1990,0.2,NA,0\n",
                )
            self.assertEqual(
                [r[0] for r in vdem.read([path], "2020")],
                ["v2x_polyarchy", "v2x_regime"],
            )

    def test_swiid(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "test.zip"
            with ZipFile(path, "w") as z:
                z.writestr(
                    "folder/a_summary.csv",
                    "country,year,gini_disp,gini_mkt\nKenya,2015,33.2,NA\n",
                )
            self.assertEqual(
                list(swiid.read([path], "2024")),
                [("gini_disp", "Kenya", 2015, "33.2", "summary.csv:2:gini_disp")],
            )

    def test_bad_data(self):
        for f, s, y, x in [
            ("ids", "DT.DOD.DECT.CD", 2020, 1),
            ("vdem", "v2x_regime", 2015, 2.1),
            ("swiid", "gini_disp", 2015, 103),
            ("wpp", "WPP_JAN", 2015, 0),
            ("pwt", "PWT_POP", 2000, "NaN"),
        ]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                validate(f, s, y, x, "2020")

    def test_digest(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "source"
            p.write_bytes(b"alteration")
            with self.assertRaises(ValueError):
                acquire(
                    p.parent, {"files": [dict(name="source", sha256="0" * 64)]}, False
                )

    def test_split(self):
        self.assertAlmostEqual(sum(split_ratio(2, 5, 3, 7)), 5 / 7 - 2 / 3)
        with self.assertRaises(ValueError):
            split_ratio(2, 5, 0, 7)

    def test_manifest(self):
        rows = json.loads((ROOT / "releases.json").read_text())
        self.assertEqual(len(set(i["id"] for i in rows)), 48)
        self.assertEqual(len(set(i["label"] for i in rows)), 48)
        for row in rows:
            for f in row["files"]:
                self.assertRegex(f["sha256"], "^[a-f0-9]{64}$")
                self.assertTrue(f["url"].startswith("https://"))
