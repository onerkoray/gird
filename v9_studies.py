"""Version 9 tables: ILO revisions by snapshot and the ILO lineage of WDI unemployment.

python v9_studies.py gird.sqlite output/tables
"""

import csv
import sqlite3
import sys
from datetime import date
from pathlib import Path

PAIRS = {"ILO_UNE_RT_15": "WDI_SL_UEM_TOTL_ZS", "ILO_LFPR_15": "WDI_SL_TLF_CACT_ZS"}


def write(out, name, header, rows):
    with open(out / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def lineage(db):
    """For each WDI edition, the ILO snapshot whose values it reproduces most often.

    Cells are country-years at least two years before the WDI edition, compared at 0.001
    percentage points. Only ILO snapshots archived before the WDI month are candidates.
    """
    rows = []
    for ilo, wdi in PAIRS.items():
        snaps = db.execute("SELECT id,label,period FROM vintage v JOIN route r ON r.vid=v.id WHERE r.track=? ORDER BY period",
                           ("ILO_UNE" if ilo.startswith("ILO_UNE") else "ILO_EAP",)).fetchall()
        values = {vid: dict(((m, y), n) for m, y, n in db.execute("SELECT m49,yr,nano FROM obs WHERE series=? AND vid=?", (ilo, vid)))
                  for vid, _, _ in snaps}
        for wid, wlabel, wperiod in db.execute("SELECT id,label,period FROM vintage WHERE family='WDI' AND period>='2018-07' ORDER BY period"):
            cutoff = int(wperiod[:4]) - 2
            w = {(m, y): n for m, y, n in db.execute("SELECT m49,yr,nano FROM obs WHERE series=? AND vid=? AND yr<=?", (wdi, wid, cutoff))}
            best = None
            for vid, label, period in snaps:
                if period >= wperiod + "-01":
                    continue
                v = values[vid]
                common = [k for k in w if k in v]
                if not common:
                    continue
                hits = sum(1 for k in common if abs(w[k] - v[k]) <= 1_000_000)
                cand = (hits / len(common), period, label, hits, len(common))
                if best is None or cand > best:
                    best = cand
            if best:
                share, period, label, hits, n = best
                lag = (date.fromisoformat(wperiod + "-01") - date.fromisoformat(period)).days
                rows.append((wdi, wlabel, ilo, label, period, n, hits, f"{share:.6f}", lag))
    return rows


def ilo_revisions(db):
    """Adjacent ILO snapshots: admitted pairs, revised pairs, and the median absolute change in points."""
    rows = []
    for series, in db.execute("SELECT series FROM catalog WHERE producer='ILO' AND channel='primary' ORDER BY series"):
        pairs = db.execute("SELECT old_n,new_n FROM audit_pairs WHERE series=? AND decision IN ('same','revised')", (series,)).fetchall()
        moved = sorted(abs(n - o) / 1e9 for o, n in pairs if o != n)
        med = moved[len(moved) // 2] if moved else None
        rows.append((series, len(pairs), len(moved), f"{len(moved) / len(pairs):.6f}", f"{med:.6f}" if med is not None else ""))
    return rows


def main(path, out):
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    write(out, "wdi_ilo_lineage", ["wdi_series", "wdi_edition", "ilo_series", "best_ilo_snapshot", "ilo_archived", "compared", "matched", "match_share", "lag_days"], lineage(db))
    write(out, "ilo_revisions", ["series", "pairs", "revised", "revised_share", "median_abs_change_points"], ilo_revisions(db))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
