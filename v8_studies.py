"""Version 8 tables: WDI revisions by series and emissions revisions by producer.

python v8_studies.py gird.sqlite output/tables
"""

import csv
import sqlite3
import statistics
import sys
from decimal import Decimal

from adapters.wdi import single
from pathlib import Path


def write(out, name, header, rows):
    with open(out / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def decimals(raw):
    """Digits after the decimal point as printed; exponent notation is expanded first."""
    d = Decimal(raw)
    return max(0, -d.as_tuple().exponent)


def material(old_raw, new_raw, old_n, new_n):
    """A change larger than half a unit in the last digit of the less precise of the two prints,
    and larger than one part in a billion (double-precision storage differences between editions).
    Two prints of the same 32-bit float (4.8789654 and 4.87896556872553) are not a change."""
    if old_n == new_n or single(float(old_raw)) == single(float(new_raw)):
        return False
    d = min(decimals(old_raw), decimals(new_raw))
    if d <= 9 and abs(new_n - old_n) <= 5 * 10 ** (8 - d):
        return False
    return abs(new_n - old_n) > abs(old_n) * 1e-9


def wdi_revisions(db):
    """Adjacent admitted WDI editions: how often a published value changes, and by how much.

    'changed' counts any difference in the stored value. 'material' ignores differences smaller
    than the printing precision of the shorter of the two values (10.64 against 10.636).
    """
    rows = []
    q = """SELECT e.series,c.domain,c.producer,v.period,e.old_n,e.new_n,a.raw,b.raw
           FROM audit_pairs e JOIN catalog c USING(series) JOIN vintage v ON v.id=e.new_id
           JOIN obs a ON (a.series,a.m49,a.yr,a.vid)=(e.series,e.m49,e.yr,e.old_id)
           JOIN obs b ON (b.series,b.m49,b.yr,b.vid)=(e.series,e.m49,e.yr,e.new_id)
           WHERE v.family='WDI' AND e.decision IN ('same','revised')"""
    groups = {}
    for series, domain, producer, period, old, new, old_raw, new_raw in db.execute(q):
        era = "2001-2009" if period < "2010" else "2010-2026"
        groups.setdefault((series, domain, producer, era), []).append((old, new, old_raw, new_raw))
    for (series, domain, producer, era), pairs in sorted(groups.items()):
        changed = [(o, n) for o, n, _, _ in pairs if o != n]
        real = [(o, n) for o, n, a, b in pairs if o != n and material(a, b, o, n)]
        rel = [abs(n - o) / abs(o) * 100 for o, n in real if o]
        rows.append((series, domain, producer, era, len(pairs), len(changed), len(real),
                     f"{len(real) / len(pairs):.6f}", f"{statistics.median(rel):.6f}" if rel else ""))
    return rows


def emissions(db, year=2015):
    """First and last loaded edition of each CO2 producer: change in country values for one reference year."""
    rows = []
    for series in ("GCP_FOSSIL_CO2", "PRIMAP_HISTCR_CO2", "PRIMAP_HISTTP_CO2"):
        vids = [v for (v,) in db.execute(
            "SELECT DISTINCT o.vid FROM obs o JOIN release_clock r USING(vid) WHERE series=? AND yr=? ORDER BY r.end_date", (series, year))]
        first, last = vids[0], vids[-1]
        a = dict(db.execute("SELECT m49,nano FROM obs WHERE series=? AND yr=? AND vid=? AND m49>0", (series, year, first)))
        b = dict(db.execute("SELECT m49,nano FROM obs WHERE series=? AND yr=? AND vid=? AND m49>0", (series, year, last)))
        common = sorted(k for k in a.keys() & b.keys() if a[k])
        rel = [abs(b[k] - a[k]) / abs(a[k]) * 100 for k in common]
        label = dict(db.execute("SELECT id,label FROM vintage WHERE id IN (?,?)", (first, last)))
        rows.append((series, year, label[first], label[last], len(vids), len(common),
                     sum(1 for k in common if a[k] != b[k]), f"{statistics.median(rel):.6f}",
                     sum(1 for x in rel if x >= 10)))
    return rows


def main(path, out):
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    write(out, "wdi_revisions", ["series", "domain", "producer", "editions", "pairs", "changed", "material", "material_share", "median_abs_pct_material"], wdi_revisions(db))
    write(out, "co2_producer_revisions", ["series", "reference_year", "first_edition", "last_edition", "editions", "areas", "changed", "median_abs_pct_change", "changed_10pct_or_more"], emissions(db))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
