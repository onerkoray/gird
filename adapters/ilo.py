"""ILO modelled estimates as archived by DBnomics: one gzip JSON-lines file per snapshot.

A file can hold the same age group under several classifications (15+ as youth/adult total and
as 10-year-band total). The first code in AGE_PRIORITY wins; the code used is kept in metadata.
"""

import gzip
import json
from decimal import Decimal

from v9_selection import AGE_PRIORITY, AGES, ILO


def read(path, r):
    track, wanted, unit = ILO[r["dataset"]]
    candidates = {}
    for n, line in enumerate(gzip.decompress(path.read_bytes()).splitlines()):
        if not line.strip():
            continue
        s = json.loads(line, parse_float=Decimal)
        dims = s["dimensions"]
        if dims.get("frequency", "A") != "A":
            continue
        group = AGES.get(dims.get("classif1"))
        series = wanted.get((dims.get("sex"), group))
        if series is None:
            continue
        key = (series, dims["ref_area"], dims["classif1"])
        if key in candidates:
            raise ValueError(("Duplicate ILO series", key, r["label"]))
        candidates[key] = (n, s, group)
    chosen = {}
    for (series, iso, code), (n, s, group) in candidates.items():
        rank = AGE_PRIORITY[group].index(code)
        if (series, iso) not in chosen or rank < chosen[series, iso][0]:
            chosen[series, iso] = (rank, n, s)
    for (series, iso), (rank, n, s) in sorted(chosen.items()):
        head, *rows = s["observations"]
        if head[:2] != ["PERIOD", "VALUE"]:
            raise ValueError("Unexpected ILO observation layout")
        for k, row in enumerate(rows, start=1):
            if row[1] is None or row[1] == "":
                continue
            yield (
                series,
                iso,
                int(row[0]),
                Decimal(row[1]),
                {"Units": unit, "Observation Status": row[2] if len(row) > 2 else ""},
                f"line{n + 1}.observations[{k}]",
                dict(ilo_series_code=s["code"], age_code=s["dimensions"]["classif1"], dbnomics_commit=r["commit"]),
            )
    missing = set(wanted.values()) - {s for s, _ in chosen}
    if missing:
        raise ValueError("ILO series missing: " + ", ".join(sorted(missing)))
