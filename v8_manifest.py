"""Write v8.json from the downloaded files: releases, URLs and SHA-256 digests.

Run once after fetch_v8.py; commit the result. Builds then verify every digest.
"""

import json
import sys
from pathlib import Path

from build import ROOT, digest
from v8_selection import PRIMAP, WDI_SERIES, WDI_VERSIONS


def main(inputs):
    files, releases = {}, []
    for seq, v in enumerate(WDI_VERSIONS, start=1):
        name = f"wdi/wdi_{v}.json.gz"
        files[name] = {
            "sha256": digest(inputs / name),
            "url": f"https://api.worldbank.org/v2/sources/57/country/all/series/{{code}}/version/{v}/time/all/data?format=json&per_page=50000",
            "series": WDI_SERIES,
            "note": "gzip JSON written by fetch_v8.py: every API response verbatim, in series order",
        }
        releases.append({"id": 800 + seq, "family": "WDI", "label": f"WDI-{v[:4]}-{v[4:]}", "period": f"{v[:4]}-{v[4:]}",
                         "track": "WDI", "seq": seq, "file": name, "version": v})
    for seq, r in enumerate(PRIMAP, start=1):
        name = "primap/" + r["file"]
        files[name] = {"sha256": digest(inputs / name), "url": r["url"], "md5": r["md5"], "doi": r["doi"]}
        releases.append({"id": 900 + seq, "family": "PRIMAP", "label": "PRIMAP-hist-" + r["version"], "period": r["published"],
                         "track": "PRIMAP", "seq": seq, "file": name, "version": r["version"], "doi": r["doi"]})
    (ROOT / "v8.json").write_text(json.dumps({"files": files, "releases": releases}, indent=1, ensure_ascii=False) + "\n")
    print(len(files), "files", len(releases), "releases")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
