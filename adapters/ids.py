from decimal import Decimal

from . import sheet

CODES = {"DT.DOD.DECT.CD", "DT.DOD.DPPG.CD", "DT.DOD.MLAT.CD"}


def read(files, period):
    rows = sheet(files[0])
    h = next(rows)
    iso = h.index("Country Code")
    key = h.index("Series Code" if "Series Code" in h else "Indicator Code")
    partner = h.index("Counterpart-Area Code") if "Counterpart-Area Code" in h else None
    years = [
        (i, int(float(x)))
        for i, x in enumerate(h)
        if str(x).split(".")[0].isdigit() and 1970 <= float(x) < int(period[:4])
    ]
    for n, row in enumerate(rows, 2):
        code = str(row[key]).strip()
        if code not in CODES or (
            partner is not None and str(row[partner]).strip() != "WLD"
        ):
            continue
        if "current US$" not in row[key - 1]:
            raise ValueError(row[key - 1])
        for i, y in years:
            if row[i] in ("", "..", None):
                continue
            yield (
                code,
                row[iso].strip(),
                y,
                Decimal(str(row[i])) / 1000000,
                f"Data!R{n}C{i + 1}",
            )
