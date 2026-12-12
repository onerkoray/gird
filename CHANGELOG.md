# Change log

## 0.9.0 · 12 December 2026

- ILO modelled estimates as a primary source: 55 snapshots (July 2018 to December 2023) of the unemployment rate (15+ and 15–24), the labour force participation rate and the employment-to-population ratio, read from the DBnomics git archive of ILOSTAT. 470,182 observations.
- Snapshots are kept per commit because ILO edition labels do not identify a fixed set of values.
- extension.py: build and replay machinery shared by versions 8 and 9. gird_v8.py now uses it; its replay still passes against the 0.8 database.
- v9.sql: user_version 9, ILO nowcasts and projections classified as forecast_or_current.
- v9_studies.py: ILO revisions, and the ILO snapshot each WDI edition reproduces (exact match, 29–165 days later, for WDI 2019–2023).
- Rust client: schema 9, compare-producers unemployment. Five new benchmarks (43). Four new Python tests (41).

## 0.8.0 · 12 December 2026

- Added Apache-2.0 licence, citation and security files and Cargo metadata.
- Documented the two economies outside the fixed ICP sample and the 173-economy result.
- Stated the leave-one-out range instead of a robustness claim and placed GIRD next to the WDI Database Archives and ALFRED.
- Added related work: Johnson et al. (2013) and Deaton and Aten (2017).
- Version 8 sources: 27 annual WDI Database Archives editions (2000–2026) for 18 series across education, labour, health, energy, environment, climate, food, macroeconomics, trade, population and welfare; 10 PRIMAP-hist releases (2.2–2.6.1) for CO2, CH4 and N2O under two scenarios. 2,976,750 observations, 37 edition records, 24 series.
- gird_v8.py builds and replays version 8 from the locked 0.7 database. v8.sql sets user_version 8. The Rust client requires schema 8 and adds six explore domains and two producer comparisons (infant, emissions).
- 32-bit storage noise in WDI archive prints is restored to the shortest decimal; the original string is kept.
- v8_studies.py: WDI revisions by series with a precision-aware materiality rule, and CO2 revisions by producer.
- Seven new benchmarks; the held-cell benchmark is split into version 7 and version 8 counts.
- The PIP world benchmark reads through the primary key; it scanned the whole panel and took minutes on Windows.
- Parquet mirror and restore.py for version 8; identity.json holds the version 8 digests, docs/identity-0.7.json the previous ones.
- verify.py checks version 8 counts (154 checks). macro.py replays the version 7 rows inside a version 8 database.

## 0.7.0 · 12 December 2026

- Added 149,713 observations from four ICP rounds, six OECD outlooks and 34 World Bank outlooks.
- Extended the read-only Rust client with revisions and a three-publisher growth comparison.
- Added source replay, printed difference checks, fixed-sample rank sensitivity and nine analytic tables.
- Combined the source, executables, SQLite, Parquet, new raw inputs and Research Note 04 in one archive.

## 0.6.0 · 12 December 2026

- Added 20 selected editions and 859,232 observations. GCP now spans nine releases. EDGAR, UCDP and MPD are new publication families.
- Introduced history and as-of queries, explicit missing cells, chronology by release date, and a quality hold policy.
- Split source record changes from contextual metadata changes. Consumers of the old changes view should update column names.
- Added an offline reconstruction path, cross-format validation, 13 analysis tables and Research Note 03.


## 0.5.0 · 12 December 2026

- Introduced five acquisition adapters and 48 releases with 696,014 additional panel observations. Added a separate UN workbook reference.
- Recorded production mechanisms, redistribution channels and comparison policies for 63 series across seven domains.
- Added a Rust query client, a separate statistical pipeline and a partitioned Parquet export. The 0.4.0 client and its CLI are not distributed in this source tree.
- Restricted the changes view to historical, admissible comparisons. The view has fewer columns than its 0.4.0 counterpart. The lower-level adjacent view retains the prior diagnostic fields.
- Added 20 result tables and checks for source identity, accounting, inference and cross-format consistency. See docs/VALIDATION.md.
