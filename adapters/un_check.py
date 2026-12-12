"""Independent parsing of UN DESA's 2024 Compact workbook."""

from python_calamine import CalamineWorkbook


def read(path):
    rows = (
        CalamineWorkbook.from_path(str(path)).get_sheet_by_name("Estimates").iter_rows()
    )
    for n, r in enumerate(rows, 1):
        if n < 17:
            continue
        if n == 17:
            if r[11] != "Total Population, as of 1 January (thousands)" or not r[
                50
            ].startswith("Under-Five Mortality"):
                raise ValueError("Unexpected UN headers")
            continue
        if r[8] == "Country/Area" and r[5] and isinstance(r[50], (int, float)):
            yield (
                int(r[4]),
                r[5],
                int(r[10]),
                round(r[11] * 1000),
                round(r[50] * 1e9),
                f"Estimates!{n}",
            )
