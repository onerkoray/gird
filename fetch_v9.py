"""Download ILO modelled-estimate snapshots from the DBnomics git archive.

python fetch_v9.py ../inputs-v9

ILOSTAT serves only the current data. DBnomics commits every ILOSTAT update to git. The edition
label in dataset.json is not a reliable edition key: values change under an unchanged label (for
example 841,104 labour-force cells under "July 2019"). GIRD therefore keeps every commit whose
selected cells differ from the previous kept commit, dated by the commit, with the ILO label as
metadata. Writes ../inputs-v9/ilo/snapshots.json.
"""

import gzip
import json
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

from adapters import ilo
from v9_selection import GIT, ILO, edition


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def raw(dataset, name, ref):
    path = urllib.parse.quote(f"{dataset}/{name}", safe="")
    return get(f"{GIT}/repository/files/{path}/raw?ref={ref}")


def packed(body):
    with tempfile.SpooledTemporaryFile() as f:
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0, compresslevel=9) as g:
            g.write(body)
        f.seek(0)
        return f.read()


def selected(blob, dataset):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.jsonl.gz"
        p.write_bytes(blob)
        return {(s, iso, yr): v for s, iso, yr, v, *_ in ilo.read(p, {"dataset": dataset, "commit": "", "label": ""})}


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    register, kept = {}, 0
    for dataset in ILO:
        commits = sorted(json.loads(get(f"{GIT}/repository/commits?path={dataset}/series.jsonl&per_page=100")),
                         key=lambda c: c["committed_date"])
        previous = None
        for c in commits:
            name = json.loads(raw(dataset, "dataset.json", c["id"]))["name"]
            blob = packed(raw(dataset, "series.jsonl", c["id"]))
            cells = selected(blob, dataset)
            if cells == previous:
                print(dataset, c["committed_date"][:10], "same selected cells", flush=True)
                continue
            previous = cells
            day = c["committed_date"][:10]
            target = out / f"{dataset}_{day}_{c['id'][:12]}.jsonl.gz"
            if not target.exists():
                target.write_bytes(blob)
            register[target.name] = {"dataset": dataset, "commit": c["id"], "committed": c["committed_date"],
                                     "ilo_label": name, "ilo_edition": edition(name), "cells": len(cells)}
            kept += 1
            print(dataset, day, edition(name), len(cells), "kept", flush=True)
    (out / "snapshots.json").write_text(json.dumps(register, indent=1, sort_keys=True) + "\n")
    print(kept, "snapshots")


if __name__ == "__main__":
    main(Path(sys.argv[1]) / "ilo")
