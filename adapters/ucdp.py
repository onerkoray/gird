import csv
from pathlib import Path

import pandas as pd

from .record import Cell

TYPES = {1: "sb", 2: "ns", 3: "os"}
BOUNDS = ["best", "low", "high"]


def aggregate(path):
    cols = ["id", "year", "country_id", "type_of_violence", *BOUNDS]
    t = pd.read_csv(
        path,
        usecols=cols,
        encoding="utf-8-sig",
        encoding_errors="replace",
        dtype="int64",
    )
    if t.id.duplicated().any() or not t.type_of_violence.isin(TYPES).all():
        raise ValueError("GED event keys or types")
    if (t[BOUNDS] < 0).any().any():
        raise ValueError("Negative estimate")
    return len(t), t.groupby(["country_id", "year", "type_of_violence"])[BOUNDS].sum()


def read(paths, release, report):
    n, b = aggregate(paths[0])
    report("distinct_ged_event_ids", n, 0)
    with Path(__file__).with_suffix(".csv").open(encoding="utf8") as f:
        codes = {int(r["id"]): r for r in csv.DictReader(f)}
    official = None
    if len(paths) == 2:
        official = (
            pd.read_csv(paths[1], encoding_errors="replace")
            .rename(columns=lambda c: c.removesuffix("_cy"))
            .set_index(["country_id", "year"], verify_integrity=True)
        )
    for typ, prefix in TYPES.items():
        x = b.xs(typ, level=2)
        if official is not None:
            if len(x.index.difference(official.index)):
                raise ValueError("Uncovered GED keys")
            # A zero is admitted only if an official country-year record supplies it.
            check = official[[prefix + "_total_deaths_" + k for k in BOUNDS]].copy()
            check.columns = BOUNDS
            if not (x.reindex(check.index, fill_value=0) == check).all().all():
                raise ValueError("GED/CY disagreement")
            x = check
            report("official_" + prefix, len(x) * 3, 0)
        for (key, y), v, lo, hi in x.itertuples():
            r = codes.get(key)
            iso = (
                r["iso"] if r and y >= int(r["from_year"]) and r["iso"] else f"GW_{key}"
            )
            yield Cell(
                "UCDP_" + prefix.upper(),
                iso,
                int(y),
                v,
                f"GW:{key}:year:{y}:type:{typ}",
                str(lo),
                str(hi),
            )
