from typing import NamedTuple


class Cell(NamedTuple):
    series: str
    iso: str
    year: int
    value: object
    locator: str
    low: str = ""
    high: str = ""
    variant: str = ""
