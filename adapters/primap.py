"""PRIMAP-hist national time series: Kyoto gases without LULUCF, two scenarios.

Releases 2.2 and earlier use 'country', 'category' and IPCM0EL. From 2.3 the columns are
'area (ISO3)' and 'category (IPCC2006_PRIMAP)' with code M.0.EL. Both name the national
total excluding land use, land-use change and forestry.
"""

import csv
from decimal import Decimal

from v8_selection import PRIMAP_ENTITIES, PRIMAP_SCENARIOS

FIRST_YEAR = 1970
TOTAL = {"IPCM0EL", "M.0.EL"}


def unit_ok(unit, entity):
    """Gigagrams per year of the row's own gas, in any of the spellings the releases use."""
    return unit in {"Gg", f"Gg {entity} / yr", f"{entity} * gigagram / a", f"{entity} * gigagram / yr"}


def columns(header):
    pick = lambda *names: next(i for i, h in enumerate(header) if h in names)
    return (
        pick("scenario", "scenario (PRIMAP-hist)"),
        pick("country", "area (ISO3)"),
        pick("category", "category (IPCC2006_PRIMAP)"),
        pick("entity"),
        pick("unit"),
    )


def read(path, r):
    with open(path, newline="", encoding="utf-8") as f:
        rows = csv.reader(f)
        header = next(rows)
        sc, ar, ca, en, un = columns(header)
        years = [(i, int(h)) for i, h in enumerate(header) if h.isdigit() and int(h) >= FIRST_YEAR]
        if not years:
            raise ValueError("No year columns")
        found = set()
        for line, row in enumerate(rows, start=2):
            if row[sc] not in PRIMAP_SCENARIOS or row[ca] not in TOTAL or row[en] not in PRIMAP_ENTITIES:
                continue
            if not unit_ok(row[un], row[en]):
                raise ValueError("Unit drift " + row[un])
            series = f"PRIMAP_{row[sc]}_{row[en]}"
            found.add(series)
            for i, yr in years:
                if row[i] == "":
                    continue
                yield (
                    series,
                    row[ar],
                    yr,
                    Decimal(row[i]),
                    {"Units": "GG_PER_YEAR"},
                    f"line{line}.{header[i]}",
                    dict(primap_version=r["version"], source_unit=row[un], category=row[ca], doi=r["doi"]),
                )
        expected = {f"PRIMAP_{s}_{e}" for s in PRIMAP_SCENARIOS for e in PRIMAP_ENTITIES}
        if found != expected:
            raise ValueError("Missing PRIMAP series: " + ", ".join(sorted(expected - found)))
