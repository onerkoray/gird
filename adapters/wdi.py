"""WDI Database Archives (World Bank API source 57): one GIRD edition per archive version.

The file is a gzip JSON document written by fetch_v8.py. It keeps every API response
verbatim, in series order, so each value can be located by series, page and row.
"""

import gzip
import json
import struct
from decimal import Decimal

from v8_selection import WDI, gird_series

# Legacy World Bank codes in early archive versions, mapped to the current ISO3 code.
# Only codes that name the same area are mapped; dissolved areas stay unmapped.
LEGACY = {"ROM": "ROU", "ZAR": "COD", "TMP": "TLS", "ADO": "AND", "WBG": "PSE", "IMY": "IMN", "KSV": "XKX"}


def single(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def restore(raw):
    """Undo single-precision storage noise: 10.3000001907349 -> 10.3.

    Some archive versions print values held as 32-bit floats with 15 digits. When the printed
    value equals a 32-bit float to within printing error, the shortest decimal that gives the same
    32-bit float is used. Shorter strings and genuine many-digit values are left unchanged.
    """
    digits = len(raw.lstrip("-").replace(".", "").lstrip("0"))
    if digits < 12:
        return None
    x = float(raw)
    f = single(x)
    if abs(f - x) > 1e-12 * max(1.0, abs(x)):
        return None
    for p in range(1, 10):
        cand = f"{f:.{p}g}"
        if single(float(cand)) == f:
            return None if Decimal(cand) == Decimal(raw) else Decimal(cand)
    return None


def read(path, r):
    doc = json.loads(gzip.decompress(path.read_bytes()), parse_float=Decimal)
    if doc["source"] != 57 or doc["version"] != r["version"]:
        raise ValueError("Wrong WDI archive file")
    seen = {}
    for block in doc["pages"]:
        code, page, resp = block["series"], block["page"], block["response"]
        if code not in WDI:
            raise ValueError("Unexpected WDI series " + code)
        src = resp["source"]
        if str(src["id"]) != "57" or int(resp["page"]) != page:
            raise ValueError("Wrong or partial WDI response")
        seen[code] = seen.get(code, 0) + len(src["data"])
        if page == int(resp["pages"]) and seen[code] != int(resp["total"]):
            raise ValueError("Incomplete WDI series " + code)
        unit = WDI[code][5]
        for n, row in enumerate(src["data"]):
            parts = {v["concept"]: v for v in row["variable"]}
            if parts["Series"]["id"] != code or parts["Version"]["id"] != r["version"]:
                raise ValueError("Mixed WDI dimensions")
            if row["value"] is None:
                continue
            iso = parts["Country"]["id"]
            yr = int(parts["Time"]["id"].removeprefix("YR"))
            meta = dict(wdi_code=code, wdi_name=parts["Series"]["value"], wdi_version_label=parts["Version"]["value"], source_area=iso)
            value = Decimal(row["value"])
            fixed = restore(str(row["value"]))
            if fixed is not None:
                meta["float32_restored_from"] = str(row["value"])
                value = fixed
            yield (
                gird_series(code),
                LEGACY.get(iso, iso),
                yr,
                value,
                {"Units": unit},
                f"{code}#page{page}.source.data[{n}]",
                meta,
            )
    missing = set(WDI) - set(seen)
    if missing:
        raise ValueError("WDI series missing from file: " + ", ".join(sorted(missing)))
