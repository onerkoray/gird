import sqlite3
import unittest
from decimal import Decimal

import numpy as np

from adapters.edgar import COMBINED
from adapters.record import Cell
from build import ROOT
from expand import interval, quality
from studies import classify, order_swaps


class RevisionDesign(unittest.TestCase):
    def test_month_bounds(self):
        self.assertEqual(interval("2024-02")[2], "2024-02-29")
        self.assertEqual(interval("2023-02")[2], "2023-02-28")
        self.assertEqual(interval("2025")[2], "2025-12-31")
        with self.assertRaises(ValueError):
            interval("2025-02-29")

    def test_low_above_best(self):
        x = Cell("UCDP_SB", "EGY", 1990, 2, "fixture", "3", "5")
        self.assertEqual(quality(x, 2000000000), "estimate_outside_reported_range")

    def test_no_implicit_zero(self):
        self.assertEqual(
            quality(Cell("EDGAR_CH4_WASTE", "GHA", 2020, Decimal("1e-10"), "cell"), 0),
            "below_fixed_point_resolution",
        )
        self.assertIsNone(quality(Cell("EDGAR_CH4_WASTE", "GHA", 2020, 0, "cell"), 0))

    def test_composite_codes(self):
        self.assertTrue({"FRA", "CHE", "ISR", "SDN", "ITA", "ESP"} <= COMBINED)

    def test_sign_boundary(self):
        a = np.array([0.1, 0.101, -1, 1, -1])
        b = np.array([-2, -2, 1, 2, -3])
        self.assertEqual(
            classify(a, b, 0.1).tolist(),
            ["near_zero", "up_to_down", "down_to_up", "both_up", "both_down"],
        )

    def test_tie_exclusion(self):
        self.assertEqual(order_swaps(np.array([1, 1, 2]), np.array([3, 2, 1])), (2, 2))

    def test_gap_policy(self):
        db = sqlite3.connect(":memory:")
        for path in ["docs/base.sql", "schema.sql", "checkpoint.sql", "upgrade.sql"]:
            db.executescript((ROOT / path).read_text())
        db.executescript("""
        INSERT INTO area VALUES(1,'TST','Test');
        INSERT INTO signature VALUES(1,'{}');
        INSERT INTO metadata VALUES(1,'{}');
        INSERT INTO catalog VALUES('U5MR','health','UN_IGME','C','primary','per_thousand','within_track');
        """)
        for i, v in enumerate([217, 219, 220, 221], 1):
            db.execute(
                "insert into vintage values(?,?,?,?,?,?)",
                (v, "IGME", str(v), "2025", "fixture", "a" * 64),
            )
            db.execute("insert into route values(?,?,?)", (v, "U5MR", i))
            db.execute(
                "insert into obs values('U5MR',1,2010,?,'1',?,1,1,'cell','','')",
                (v, i * 10**9),
            )
        db.execute("insert into quality values('U5MR',1,2010,221,'fixture')")
        self.assertEqual(
            db.execute("select decision from audit_pairs order by old_id").fetchall(),
            [("archive_gap",), ("revised",), ("quality_hold",)],
        )
        self.assertEqual(db.execute("select count(*) from changes").fetchone()[0], 1)
