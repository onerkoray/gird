"""Small deterministic fixtures without network or publisher dependencies."""

import json
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from adapters import gep, icp, oecd
from macro_studies import sensitivity, split_level

TABLE = """2018 2019 2020e 2021f 2022f 2020e 2021f
United States 9.9 9.9 9.9 9.9 9.9 9.9 9.9
World 1.0 2.0 -3.0 4.0 5.0 -0.1 0.2
United States 2.0 3.0 -4.0 5.0 6.0 - 0.4 0.2
Japan 1.0 2.0 -3.0 4.0 5.0 -0.1 0.2
China 1.0 2.0 -3.0 4.0 5.0 -0.1 0.2"""


class Macro(unittest.TestCase):
    def test_gep_columns(self):
        cells = list(gep.parse(TABLE))
        self.assertEqual(len(cells), 20)
        self.assertEqual(cells[7][:4], ("USA", 2020, Decimal("-4.0"), "-0.4"))
        self.assertIsNone(cells[9][3])

    def test_gep_missing_column(self):
        with self.assertRaises(ValueError):
            list(gep.parse(TABLE.replace("5.0 6.0", "6.0")))

    def test_gep_missing_world(self):
        with self.assertRaises(ValueError):
            list(gep.parse(TABLE.replace("World", "Region")))

    def test_oecd_edition(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "test.csv"
            p.write_text("DATAFLOW,FREQ\nother,A\n")
            with self.assertRaises(ValueError):
                list(oecd.source(p, 116))

    def test_icp_pagination(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "test.json"
            p.write_text(json.dumps(dict(source={"id": "90"}, pages=2)))
            with self.assertRaises(ValueError):
                list(icp.read(p, {"source": "90"}))

    def test_icp_wrong_series(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "test.json"
            p.write_text(
                json.dumps(
                    dict(
                        source={
                            "id": "90",
                            "data": [
                                dict(variable=[dict(concept="Series", id="9020000")])
                            ],
                        },
                        pages=1,
                        total=1,
                    )
                )
            )
            with self.assertRaises(ValueError):
                list(icp.read(p, {"source": "90", "code": "1000000"}))

    def test_split_sign_and_sum(self):
        a, b = split_level(20, 30, 10, 20)
        self.assertEqual((a, b), (17.5, -7.5))
        self.assertEqual(split_level(30, 20, 20, 10), (-a, -b))

    def test_split_denominator(self):
        with self.assertRaises(ValueError):
            split_level(1, 2, 0, 3)

    def test_balanced(self):
        rows = [
            (i, k, t, i, 5 - i if k == "EDUCATION" else i)
            for i in range(1, 6)
            for t in (2011, 2017)
            for k in ("GDP", "AIC", "HEALTH", "EDUCATION")
        ]
        f = pd.DataFrame(
            rows[:-1], columns="iso category yr old_ppp_pc new_ppp_pc".split()
        )
        s, b = sensitivity(f)
        self.assertEqual(len(b), 32)
        np.testing.assert_allclose(s[s.category == "EDUCATION"].gap_pp, 100)
        with self.assertRaises(ValueError):
            sensitivity(pd.concat([f, f]))
