import csv

from .record import Cell


def read(paths, release, report):
    edition = int(release["label"][3:7])
    with paths[0].open(encoding="latin1", newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            iso = r["ISO 3166-1 alpha-3"]
            if r["Country"] == "St. Kitts-Nevis-Anguilla":
                iso = "historical_KNA"
            y = int(r["Year"])
            if 1990 <= y < edition and r["Total"] != "":
                yield Cell("GCP_FOSSIL_CO2", iso, y, r["Total"], f"csv:{n}:Total")
