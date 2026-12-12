"""Version 8 adapters and selection rules, with small fixtures and no network."""

import gzip
import json
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from adapters import primap, wdi
from v8_selection import WDI, WDI_SERIES, annual


def response(code, version, rows, page=1, pages=1, total=None):
    data = [
        {"variable": [
            {"concept": "Country", "id": iso, "value": iso},
            {"concept": "Time", "id": f"YR{yr}", "value": str(yr)},
            {"concept": "Series", "id": code, "value": "name " + code},
            {"concept": "Version", "id": version, "value": "label"},
        ], "value": val}
        for iso, yr, val in rows
    ]
    return {"page": page, "pages": pages, "per_page": 50000, "total": len(data) if total is None else total,
            "source": {"id": "57", "name": "WDI Database Archives", "data": data}}


def wdi_file(d, version, extra=None, drop=None):
    pages = []
    for code in WDI_SERIES:
        if code == drop:
            continue
        rows = (extra or {}).get(code, [])
        pages.append({"series": code, "page": 1, "response": response(code, version, rows)})
    p = Path(d) / "w.json.gz"
    p.write_bytes(gzip.compress(json.dumps({"source": 57, "version": version, "series": WDI_SERIES, "pages": pages}).encode()))
    return p


class SinglePrecision(unittest.TestCase):
    def test_storage_noise_is_removed_and_real_digits_are_kept(self):
        self.assertEqual(wdi.restore("10.3000001907349"), Decimal("10.3"))
        self.assertEqual(wdi.restore("-3.20000004768372"), Decimal("-3.2"))
        self.assertIsNone(wdi.restore("10.6355498152"))
        self.assertIsNone(wdi.restore("10.64"))
        self.assertIsNone(wdi.restore("84979913"))

    def test_restored_value_keeps_the_original_string(self):
        with TemporaryDirectory() as d:
            p = wdi_file(d, "200004", {"SL.UEM.TOTL.ZS": [("TUR", 2005, 10.3000001907349)]})
            (cell,) = list(wdi.read(p, {"version": "200004"}))
        self.assertEqual(cell[3], Decimal("10.3"))
        self.assertEqual(cell[6]["float32_restored_from"], "10.3000001907349")


class Selection(unittest.TestCase):
    def test_annual_rule(self):
        v = ["200904", "200905", "200910", "201004", "201007", "201012", "201109"]
        self.assertEqual(annual(v), ["200905", "201007", "201109"])


class WdiArchive(unittest.TestCase):
    def test_values_units_and_legacy_codes(self):
        with TemporaryDirectory() as d:
            p = wdi_file(d, "200004", {"SE.PRM.ENRR": [("ROM", 1999, 98.5), ("TUR", 1999, None), ("TUR", 1998, 100.25)]})
            cells = list(wdi.read(p, {"version": "200004"}))
        self.assertEqual([(c[0], c[1], c[2], c[3]) for c in cells],
                         [("WDI_SE_PRM_ENRR", "ROU", 1999, Decimal("98.5")), ("WDI_SE_PRM_ENRR", "TUR", 1998, Decimal("100.25"))])
        self.assertEqual(cells[0][4], {"Units": WDI["SE.PRM.ENRR"][5]})
        self.assertEqual(cells[0][6]["source_area"], "ROM")

    def test_partial_series_is_rejected(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "w.json.gz"
            pages = [{"series": c, "page": 1, "response": response(c, "200004", [], total=5 if c == "SE.PRM.ENRR" else None)} for c in WDI_SERIES]
            p.write_bytes(gzip.compress(json.dumps({"source": 57, "version": "200004", "series": WDI_SERIES, "pages": pages}).encode()))
            with self.assertRaises(ValueError):
                list(wdi.read(p, {"version": "200004"}))

    def test_missing_series_is_rejected(self):
        with TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                list(wdi.read(wdi_file(d, "200004", drop="SP.POP.TOTL"), {"version": "200004"}))

    def test_wrong_version_is_rejected(self):
        with TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                list(wdi.read(wdi_file(d, "200004"), {"version": "201007"}))


OLD = """scenario,country,category,entity,unit,1969,1970,1971
HISTCR,TUR,IPCM0EL,CO2,Gg,1.00e+04,1.10e+04,
HISTTP,TUR,IPCM0EL,CO2,Gg,1.20e+04,1.30e+04,1.40e+04
HISTCR,TUR,IPCM0EL,CH4,Gg,1,2,3
HISTTP,TUR,IPCM0EL,CH4,Gg,1,2,3
HISTCR,TUR,IPCM0EL,N2O,Gg,1,2,3
HISTTP,TUR,IPCM0EL,N2O,Gg,1,2,3
HISTCR,TUR,IPC1,CO2,Gg,9,9,9
"""

NEW = """source,scenario (PRIMAP-hist),area (ISO3),entity,unit,category (IPCC2006_PRIMAP),1970,1971
PRIMAP-hist_v2.4,HISTCR,TUR,CO2,Gg CO2 / yr,M.0.EL,11000.0,12000
PRIMAP-hist_v2.4,HISTTP,TUR,CO2,Gg CO2 / yr,M.0.EL,13000,
PRIMAP-hist_v2.4,HISTCR,TUR,CH4,Gg CH4 / yr,M.0.EL,1,2
PRIMAP-hist_v2.4,HISTTP,TUR,CH4,Gg CH4 / yr,M.0.EL,1,2
PRIMAP-hist_v2.4,HISTCR,TUR,N2O,Gg N2O / yr,M.0.EL,1,2
PRIMAP-hist_v2.4,HISTTP,TUR,N2O,Gg N2O / yr,M.0.EL,1,2
"""


class Primap(unittest.TestCase):
    def read(self, text):
        with TemporaryDirectory() as d:
            p = Path(d) / "p.csv"
            p.write_text(text)
            return list(primap.read(p, {"version": "t", "doi": "10/x"}))

    def test_old_and_new_layouts_agree_on_series_and_units(self):
        old = {(c[0], c[2]): (c[3], c[4]["Units"]) for c in self.read(OLD)}
        new = {(c[0], c[2]): (c[3], c[4]["Units"]) for c in self.read(NEW)}
        self.assertEqual(old[("PRIMAP_HISTCR_CO2", 1970)], (Decimal("1.10e+04"), "GG_PER_YEAR"))
        self.assertEqual(new[("PRIMAP_HISTCR_CO2", 1970)], (Decimal("11000.0"), "GG_PER_YEAR"))
        self.assertNotIn(("PRIMAP_HISTCR_CO2", 1969), old)
        self.assertNotIn(("PRIMAP_HISTCR_CO2", 1971), old)
        self.assertNotIn(("PRIMAP_HISTTP_CO2", 1971), new)

    def test_unit_drift_is_rejected(self):
        with self.assertRaises(ValueError):
            self.read(NEW.replace("Gg CH4 / yr,M.0.EL,1,2\nPRIMAP-hist_v2.4,HISTTP", "Mt CH4 / yr,M.0.EL,1,2\nPRIMAP-hist_v2.4,HISTTP", 1))

    def test_unit_spellings_across_releases(self):
        self.assertTrue(primap.unit_ok("CH4 * gigagram / a", "CH4"))
        self.assertTrue(primap.unit_ok("CO2 * gigagram / yr", "CO2"))
        self.assertFalse(primap.unit_ok("CO2 * gigagram / a", "CH4"))
        self.assertFalse(primap.unit_ok("GgCO2eq", "CO2"))

    def test_missing_series_is_rejected(self):
        with self.assertRaises(ValueError):
            self.read("\n".join(line for line in NEW.splitlines() if "N2O" not in line))


if __name__ == "__main__":
    unittest.main()
