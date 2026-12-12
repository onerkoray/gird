from collections import defaultdict
from math import fsum

from python_calamine import CalamineWorkbook

from .record import Cell

COMBINED = {"CHE", "ESP", "FRA", "ISR", "ITA", "SDN", "SCG", "ANT"}
GASES = {"GWP_100_AR5_CH4": "CH4", "GWP_100_AR5_N2O": "N2O"}


def read(paths, release, report):
    book = CalamineWorkbook.from_path(str(paths[0]))
    t = book.get_sheet_by_name("GHG_by_sector_and_country").to_python()
    h = t[0]
    if h[:4] != ["Substance", "Sector", "EDGAR Country Code", "Country"]:
        raise ValueError(h)
    if list(map(int, h[4:])) != list(range(1970, int(release["period"]))):
        raise ValueError("Year grid changed")
    sums = defaultdict(list)
    for n, (gas, sector, k, name, *values) in enumerate(t[1:], 2):
        if not k or k in COMBINED or len(k) != 3:
            continue
        for j, x in enumerate(values):
            if x == "":
                continue
            y = int(h[j + 4])
            sums[k, y].append(float(x))
            if gas not in GASES:
                continue
            col = sector.upper().replace(" ", "_")
            if col == "FUEL_PRODUCTION":
                col = "FUEL_EXPLOITATION"
            yield Cell(
                f"EDGAR_{GASES[gas]}_{col}",
                k,
                y,
                x,
                f"GHG_by_sector_and_country!R{n}C{j + 5}",
                variant=sector,
            )
    # Check all gases against the independent workbook total. Only CH4 and N2O leave the adapter.
    rows = book.get_sheet_by_name("GHG_totals_by_country").to_python()
    if rows[0][2:] != h[4:]:
        raise ValueError("Different year coverage")
    errors = []
    for k, name, *values in rows[1:]:
        if k in COMBINED:
            continue
        for j, x in enumerate(values):
            key = k, int(h[j + 4])
            if x != "" and key in sums:
                errors.append(abs(fsum(sums[key]) - x))
    if len(errors) < 9500 or max(errors) > 1e-6:
        raise ValueError(("EDGAR totals", len(errors), max(errors, default=None)))
    report("sector_reconciliation", len(errors), max(errors))
