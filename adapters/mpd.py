import csv
from pathlib import Path

from python_calamine import CalamineWorkbook

from .record import Cell


def read(paths, release, report):
    w = CalamineWorkbook.from_path(str(paths[0]))
    if release["id"] == 631:
        t = w.get_sheet_by_index(0).to_python()
        with Path(__file__).with_suffix(".csv").open(encoding="utf8") as f:
            for r in csv.DictReader(f):
                c = int(r["column"])
                if t[2][c].strip() != r["source_name"]:
                    raise ValueError("Changed MPD header")
                if not r["iso"]:
                    continue
                for n, row in enumerate(t[3:], 4):
                    if (
                        isinstance(row[0], (float, int))
                        and 1900 <= row[0] <= 2010
                        and isinstance(row[c], (float, int))
                    ):
                        yield Cell(
                            "MPD_PC_1990",
                            r["iso"],
                            int(row[0]),
                            row[c],
                            f"PerCapitaGDPUpdate!R{n}C{c + 1}",
                        )
        return
    t = w.get_sheet_by_name("Full data").to_python()
    j = "rgdpnapc" if release["id"] == 632 else "gdppc"
    for n, row in enumerate(t[1:], 2):
        d = dict(zip(t[0], row))
        if (
            not d["countrycode"]
            or not isinstance(d["year"], (float, int))
            or d["year"] < 1900
        ):
            continue
        for column, series in [(j, "MPD_PC_2011"), ("pop", "MPD_POP")]:
            if isinstance(d[column], (float, int)):
                yield Cell(
                    series,
                    d["countrycode"],
                    int(d["year"]),
                    d[column],
                    f"Full data!{n}:{column}",
                    variant=column,
                )
