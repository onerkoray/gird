"""Write v9.json from the ILO snapshots downloaded by fetch_v9.py."""

import json
import sys
from pathlib import Path

from build import ROOT, digest
from v9_selection import ARCHIVE, ILO


def main(inputs):
    snaps = json.loads((inputs / "ilo" / "snapshots.json").read_text())
    files, releases, vid = {}, [], 1000
    for dataset, (track, _, _) in ILO.items():
        rows = sorted((v["committed"], k, v) for k, v in snaps.items() if v["dataset"] == dataset)
        for seq, (_, fname, v) in enumerate(rows, start=1):
            name = "ilo/" + fname
            day = v["committed"][:10]
            files[name] = {"sha256": digest(inputs / name), "url": f"{ARCHIVE}/-/raw/{v['commit']}/{dataset}/series.jsonl",
                           "commit": v["commit"], "ilo_label": v["ilo_label"]}
            vid += 1
            # The label carries the ILO edition (year and month) before the archive date;
            # v9.sql reads the edition year from characters 9-12.
            releases.append({"id": vid, "family": "ILO", "label": f"{track.replace('_', '-')}-{v['ilo_edition']}@{day}",
                             "period": day, "track": track, "seq": seq, "file": name, "dataset": dataset,
                             "commit": v["commit"], "ilo_edition": v["ilo_edition"]})
    (ROOT / "v9.json").write_text(json.dumps({"files": files, "releases": releases}, indent=1, ensure_ascii=False) + "\n")
    print(len(releases), "releases")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
