"""Parse selected calendar-year rows of World Bank GEP summary tables."""

import re
import subprocess
from decimal import Decimal
from zipfile import ZipFile

AREAS = dict(
    zip(
        "World|United States|Japan|United Kingdom|China|Indonesia|Thailand|Russia|Russian Federation|Turkey|Türkiye|Poland|Brazil|Mexico|Argentina|Saudi Arabia|United Arab Emirates|Sri Lanka|Nigeria|South Africa|Angola|Colombia|Malaysia|Philippines".split(
            "|"
        ),
        "WLD USA JPN GBR CHN IDN THA RUS RUS TUR TUR POL BRA MEX ARG SAU ARE LKA NGA ZAF AGO COL MYS PHL".split(),
        strict=True,
    )
)


def extract(path, name):
    if path.suffix == ".zip":
        with ZipFile(path) as z:
            pdf = z.read(name)
    else:
        pdf = path.read_bytes()
    data = subprocess.run(
        ["pdftotext", "-layout", "-f", "1", "-l", "1", "-", "-"],
        input=pdf,
        capture_output=True,
        check=True,
    ).stdout.decode()
    if "January-2018" in name:
        # The embedded font maps glyphs to ASCII minus 29.
        data = "\n".join(
            "".join(chr(ord(c) + 29) if c != " " else c for c in line)
            for line in data.split("\n")
        )
    return data.replace("⫺", "-").replace("−", "-").replace("–", "-").replace("*", "")


def parse(data):
    head = None
    rows = {}
    for n, line in enumerate(data.split("\n"), 1):
        text = " ".join(line.split()).replace("- ", "-")
        if head is None:
            y = list(map(int, re.findall(r"\b20\d\d", text)))
            if len(y) >= 5 and y[:5] == list(range(y[0], y[0] + 5)):
                head = y
            continue
        if not rows and not text.startswith("World "):
            continue
        for area, iso in AREAS.items():
            if not text.startswith(area + " ") or iso in rows:
                continue
            tokens = text[len(area) :].strip().split()
            if not re.fullmatch(r"-?\d+\.\d", tokens[0]):
                continue
            if len(tokens) != len(head) or not all(
                re.fullmatch(r"-?\d+\.\d", x) for x in tokens
            ):
                raise ValueError((head, text))
            rows[iso] = (n, area, tokens)
    if head is None or not {"WLD", "CHN", "JPN", "USA"} <= rows.keys():
        raise ValueError((head, list(rows)))
    k = len(set(head))
    if head[:k] != list(range(head[0], head[0] + k)) or len(set(head[k:])) != len(
        head[k:]
    ):
        raise ValueError(head)
    for iso, (n, area, tokens) in rows.items():
        diffs = dict(zip(head[k:], tokens[k:], strict=True))
        for yr, v in zip(head[:k], tokens[:k], strict=True):
            yield iso, yr, Decimal(v), diffs.get(yr), n, area


def read(path, r):
    name = r["member"]
    for iso, yr, x, d, n, area in parse(extract(path, name)):
        yield (
            "GEP_GDP",
            iso,
            yr,
            x,
            {"Units": "PERCENT"},
            f"{name}#p1:line={n}:{area}",
            dict(published_delta=d),
        )
