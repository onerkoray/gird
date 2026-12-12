"""Each reader emits (series, area key, reference year, value, source locator)."""

import csv
from io import BytesIO, TextIOWrapper
from zipfile import ZipFile


def sheet(path):
    from python_calamine import CalamineWorkbook as Workbook

    if path.suffix == ".zip":
        with ZipFile(path) as z:
            [member] = [s for s in z.namelist() if s.endswith(".xlsx")]
            book = Workbook.from_filelike(BytesIO(z.read(member)))
    else:
        book = Workbook.from_path(str(path))
    yield from book.get_sheet_by_name("Data").iter_rows()


def table(path, suffix=".csv"):
    with ZipFile(path) as z:
        [name] = [
            n
            for n in z.namelist()
            if n.lower().endswith(suffix) and not n.startswith("__") and "/._" not in n
        ]
        with TextIOWrapper(z.open(name), encoding="utf-8-sig", newline="") as f:
            yield from csv.DictReader(f)
