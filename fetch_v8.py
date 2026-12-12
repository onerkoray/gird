"""Download the version 8 source files: WDI Database Archives and PRIMAP-hist.

Run from the source directory: python fetch_v8.py ../inputs-v8 [--only wdi|primap]
Existing files are kept. Digests are recorded by v8_manifest.py, never here.
"""

import argparse
import gzip
import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from v8_selection import PRIMAP, WDI_SERIES, WDI_VERSIONS, wdi_url

UA = {"User-Agent": "GIRD/0.8 (research archive; reproducible download)"}


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def wdi(out):
    out.mkdir(parents=True, exist_ok=True)
    for v in WDI_VERSIONS:
        target = out / f"wdi_{v}.json.gz"
        if target.exists():
            continue
        def series(code):
            out, page = [], 1
            while True:
                body = json.loads(get(wdi_url(v, code, page)))
                out.append({"series": code, "page": page, "response": body})
                if page >= int(body["pages"]):
                    return out
                page += 1

        # Three requests at a time; the order in the file stays the series order.
        with ThreadPoolExecutor(3) as pool:
            pages = [b for blocks in pool.map(series, WDI_SERIES) for b in blocks]
        doc = {"source": 57, "version": v, "series": WDI_SERIES, "pages": pages}
        raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
        tmp = target.with_suffix(".partial")
        with open(tmp, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, compresslevel=9) as g:
            g.write(raw)
        tmp.rename(target)
        print("wdi", v, len(pages), "pages", target.stat().st_size, flush=True)


def primap(out):
    out.mkdir(parents=True, exist_ok=True)
    for rec in PRIMAP:
        target = out / rec["file"]
        if target.exists():
            continue
        data = get(rec["url"])
        if hashlib.md5(data).hexdigest() != rec["md5"]:
            raise ValueError("Zenodo checksum mismatch " + rec["file"])
        tmp = target.with_suffix(".partial")
        tmp.write_bytes(data)
        tmp.rename(target)
        print("primap", rec["version"], len(data), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--only", choices=["wdi", "primap"])
    a = p.parse_args()
    if a.only in (None, "wdi"):
        wdi(a.out / "wdi")
    if a.only in (None, "primap"):
        primap(a.out / "primap")
