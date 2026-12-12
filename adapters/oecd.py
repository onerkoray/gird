"""Annual OECD Economic Outlook. Require an exact GDP-only cross-query match."""

import csv
from decimal import Decimal

UNITS = {"PA": "PERCENT", "PT_LF": "PERCENT_LABOUR_FORCE", "PT_B1GQ": "PERCENT_GDP"}
MEASURES = set(
    "GDPV_ANNPCT CPV_ANNPCT ITV_ANNPCT XGSV_ANNPCT MGSV_ANNPCT UNR PGDP_ANNPCT CBGDPR GGFLQ".split()
)


def source(path, n):
    with path.open(encoding="utf-8-sig", newline="") as f:
        for line, r in enumerate(csv.DictReader(f), 2):
            if (
                r["DATAFLOW"] != f"OECD.ECO.MAD:DSD_EO_{n}@DF_EO_{n}(1.0)"
                or r["FREQ"] != "A"
                or r["UNIT_MULT"] != "0"
                or r["MEASURE"] not in MEASURES
            ):
                raise ValueError("OECD edition or unit mismatch")
            yield line, r


def read(path, r, checks):
    n = r["edition"]

    def key(a):
        return a["REF_AREA"], int(a["TIME_PERIOD"])

    control = {}
    for _, a in source(path.parent / r["check"], n):
        if key(a) in control or a["MEASURE"] != "GDPV_ANNPCT":
            raise ValueError("Invalid OECD check")
        control[key(a)] = a["OBS_VALUE"]
    total = len(control)
    seen = set()
    for line, a in source(path, n):
        measure = a["MEASURE"]
        seen.add(measure)
        if measure == "GDPV_ANNPCT" and control.pop(key(a), None) != a["OBS_VALUE"]:
            raise ValueError("GDP cross-query disagreement")
        flags = {
            k: a[k]
            for k in ["BASE_PER", "METHODOLOGY", "PRICE_BASE", "ADJUSTMENT", "CURRENCY"]
        }
        flags.update(Units=UNITS[a["UNIT_MEASURE"]])
        yield (
            "EO_" + measure,
            *key(a),
            Decimal(a["OBS_VALUE"]),
            flags,
            f"line={line}",
            dict(status=a["OBS_STATUS"], decimals=a["DECIMALS"]),
        )
    if control or seen != MEASURES:
        raise ValueError("Incomplete OECD selection")
    checks.append((r["id"], "gdp_cross_query", total, 0))
