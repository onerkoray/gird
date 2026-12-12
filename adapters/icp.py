"""ICP API classification, category and year are separate dimensions."""

import json
from decimal import Decimal

FIELDS = {
    "PPPGlob": ("PPP", "LCU_PER_INTERNATIONAL_DOLLAR"),
    "PCAP.PP": ("PPP_PC", "PPP_USD_PER_PERSON"),
    "PX.WL": ("PLI", "INDEX_WORLD_100"),
    "PP.CD": ("PPP_TOTAL", "PPP_USD_BILLIONS"),
    "PCAP.CD": ("USD_PC", "USD_PER_PERSON"),
    "CD": ("USD_TOTAL", "USD_BILLIONS"),
}


def read(path, r):
    d = json.loads(path.read_bytes(), parse_float=Decimal)
    src = d["source"]
    if src["id"] != r["source"] or d["pages"] != 1 or len(src["data"]) != d["total"]:
        raise ValueError("Wrong or partial ICP source")
    for n, row in enumerate(src["data"]):
        parts = {v["concept"]: v["id"] for v in row["variable"]}
        if parts["Series"] != r["code"]:
            raise ValueError("Unexpected expenditure category")
        code = parts["Classification"]
        if row["value"] is None or code not in FIELDS:
            continue
        field, unit = FIELDS[code]
        iso = parts["Country"]
        yr = int(parts["Time"].removeprefix("YR"))
        val = Decimal(row["value"])
        if code == "PPPGlob" and iso == "USA" and val != 1:
            raise ValueError("ICP numeraire")
        if code == "PPPGlob" and val <= 0:
            raise ValueError("Invalid parity")
        yield (
            "ICP_" + r["category"] + "_" + field,
            iso,
            yr,
            val,
            {"Units": unit, "classification": code},
            f"source.data[{n}]",
            dict(snapshot_updated=d["lastupdated"]),
        )
