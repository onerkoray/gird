"""ILO snapshot adapter and edition labels, with small fixtures and no network."""

import gzip
import json
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from adapters import ilo
from v9_selection import edition


def line(area, sex, age, rows, freq="A"):
    return json.dumps({"code": f"{area}.{sex}.{age}", "dimensions": {"ref_area": area, "sex": sex, "classif1": age, "frequency": freq},
                       "observations": [["PERIOD", "VALUE", "OBSV_STATUS"], *rows]})


def snapshot(d, lines):
    p = Path(d) / "s.jsonl.gz"
    p.write_bytes(gzip.compress("\n".join(lines).encode()))
    return p


R = {"dataset": "UNE_2EAP_SEX_AGE_RT", "commit": "abc", "label": "t"}


class Editions(unittest.TestCase):
    def test_label_spellings(self):
        self.assertEqual(edition("Unemployment rate -- ILO modelled estimates, Nov. 2023 (%)"), "2023-11")
        self.assertEqual(edition("x -- ILO modelled estimates, November 2019 (%)"), "2019-11")
        self.assertEqual(edition("ILO estimates / ILO modelled estimates / y -- ILO modelled estimates, May 2017 (%)"), "2017-05")


class Snapshot(unittest.TestCase):
    def test_selected_groups_and_values(self):
        with TemporaryDirectory() as d:
            p = snapshot(d, [
                line("ZAF", "SEX_T", "AGE_YTHADULT_YGE15", [["2019", 28.181, "R"], ["2020", None, ""]]),
                line("ZAF", "SEX_T", "AGE_YTHADULT_Y15-24", [["2019", 57.0, ""]]),
                line("ZAF", "SEX_F", "AGE_YTHADULT_YGE15", [["2019", 30.0, ""]]),
                line("ZAF", "SEX_T", "AGE_YTHADULT_YGE25", [["2019", 20.0, ""]]),
                line("ZAF", "SEX_T", "AGE_YTHADULT_YGE15", [["2019Q1", 1.0, ""]], freq="Q").replace('"code": "ZAF', '"code": "Q.ZAF'),
            ])
            cells = list(ilo.read(p, R))
        got = sorted((c[0], c[1], c[2], c[3]) for c in cells)
        self.assertEqual(got, [("ILO_UNE_RT_15", "ZAF", 2019, Decimal("28.181")), ("ILO_UNE_RT_15_24", "ZAF", 2019, Decimal("57.0"))])
        status = {c[0]: c[4]["Observation Status"] for c in cells}
        self.assertEqual(status["ILO_UNE_RT_15"], "R")

    def test_preferred_age_code_wins(self):
        with TemporaryDirectory() as d:
            p = snapshot(d, [
                line("AUT", "SEX_T", "AGE_10YRBANDS_TOTAL", [["2019", 61.0, ""]]),
                line("AUT", "SEX_T", "AGE_YTHADULT_YGE15", [["2019", 60.9, ""]]),
            ])
            (cell,) = list(ilo.read(p, {"dataset": "EAP_2WAP_SEX_AGE_RT", "commit": "abc", "label": "t"}))
        self.assertEqual(cell[3], Decimal("60.9"))
        self.assertEqual(cell[6]["age_code"], "AGE_YTHADULT_YGE15")

    def test_missing_series_is_rejected(self):
        with TemporaryDirectory() as d:
            p = snapshot(d, [line("ZAF", "SEX_T", "AGE_YTHADULT_YGE15", [["2019", 28.1, ""]])])
            with self.assertRaises(ValueError):
                list(ilo.read(p, R))


if __name__ == "__main__":
    unittest.main()
