"""Stage the 23 source files required by audit_sources.py."""

import argparse
import csv
import json
import shutil
from pathlib import Path

from build import ROOT, acquire


def run(folder, fetch):
    folder.mkdir(exist_ok=True, parents=True)
    names = {
        101: "WEOhistorical.xlsx",
        221: "Under-five_Mortality_Rates_2024.xlsx",
        222: "Under-five_Mortality_Rates_2025-1.xlsx",
        311: "gcb24.csv",
        312: "gcb25.csv",
        313: "gcb26.csv",
    }
    inputs = []
    for r in csv.DictReader(
        (ROOT / "legacy.csv").read_text(encoding="utf8").splitlines()
    ):
        key = int(r["id"])
        if r["family"] == "PIP_GROUP":
            names[key] = r["label"] + ".json"
        if key in names:
            inputs.append(dict(name=names[key], url=r["url"], sha256=r["sha256"]))
    for r in json.loads((ROOT / "releases.json").read_text()):
        if r["id"] in (502, 503, 504, 509) or 522 <= r["id"] <= 528:
            inputs.extend(r["files"])
    for entry in inputs:
        if entry["name"] in (
            "id18.zip",
            "id19.zip",
            "id21jan.zip",
            "id24.xlsx",
        ) or entry["name"].startswith("pwt"):
            source = ROOT / "raw" / entry["name"]
            if source.exists() and not (folder / entry["name"]).exists():
                shutil.copyfile(source, folder / entry["name"])
        acquire(folder, {"files": [entry]}, fetch)
    print(len(inputs), "source files verified")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    run(a.folder, a.fetch)
