# Architecture and evidence boundaries

1. For incremental acquisition the locked 0.4.0 SQLite snapshot preserves the existing PIP, IGME, WEO, SDG, GCP, HDRO and MPI pipeline. See legacy.csv, base.sql, BASE_METHODS.md and BASE_CODEBOOK.md for that version only. Its original run commands belong to the 0.4.0 distribution. Legacy adapters have not yet been migrated.
2. build.py validates the base and the 51 files for 48 additional releases in releases.json. It checks one further official workbook in validation.json. File discovery is never part of a build. Each Python adapter yields a series, source area, reference year, numeric value and locator. The common loader resolves keys, applies unit and range contracts, quarantines *every* record in a conflicting key and writes a temporary SQLite database. The final path appears only after integrity checks.
3. schema.sql extends the base dimensions. checkpoint.sql adds the official UN reference and narrows changes to admitted revision policies. The Rust client links bundled SQLite. It binds user arguments as parameters. It never submits arbitrary CLI strings as SQL. Statistical estimation and acquisition run separately in Python.
4. columnar.py emits Zstandard Parquet facts by domain and producer. Include channel when grouping. A producer may appear through both a direct and a distribution channel. Dimensions include source metadata, signatures, the quarantine, exclusion counts, survey archive and UN reference. Every integer amount in obs.nano uses nine decimal places in the analysis unit. New raw strings represent parsed or converted numbers. Use the locator and digest to reconstruct original spreadsheet cells.
5. analysis.py produces 20 CSV files. studies.py adds 13 tables. verify.py checks the database, the release manifests and econometric output. The independent estimator uses Statsmodels. The optional DuckDB check compares counts and four integer sums per series, including products with year, area and vintage. It complements the field-level export check.

## SQL entry points

| Relation | Intended use |
|---|---|
| panel | Values and source links with channel, producer, mechanism and policy |
| catalog | Series-level classification. Check evidence.unit for each observation |
| vintage, route, edges | Edition identifiers, order and comparison graph |
| adjacent | Low-level pairs including incompatible records. Inspect state |
| eligible, changes | Admitted historical edges and the changed subset |
| un_reference, reference_source | Official UN Compact values, locators and lock |
| distribution_check | IGME and SDG, UN mortality comparator, population panels |
| quarantine, exclusions | Conflicting records and counts outside the crosswalk |

The comparison policy excludes SDG republications, ordinal classes, GDP levels and known WEO forecast/current pairs from changes. Positive keys restrict this view to M49 areas. Dedicated benchmark tables may include global aggregates or additional special keys and identify their samples separately. Metadata changes include a change in the release manifest itself. They are not reliable indicators of a methodological change.

## Version 6 additions

expand.py consumes a hash-locked v5 panel and loads GCP, EDGAR, UCDP and MPD releases from expansion.json. upgrade.sql introduces release_clock, reconciliations, quality and audit_pairs. The latter adds policy decisions to the low-level adjacent view. The changes view restricts results to admitted numerical revisions. A series may use a distinct analytical comparison route in studies.py.

The Rust client now orders columns by the publication clock and the route sequence. Vintage IDs are opaque. The early GCP editions have larger IDs than the later ones. History and as-of output carry source locators and status. A value with a quality hold remains visible with an explicit status. Statistical use requires handling that flag.

The alternative restore.py path uses only version 7 Parquet files and trusted schema scripts from the repository. SQLite recomputes generated fields. File-level checksums cover distributed archives internally. identity.json covers table contents in deterministic key order. The loader refuses a pre-existing output or work file.

This build was exercised at 3.48 million observations. The acquisition path runs in Python and reads some workbooks in memory. Throughput at 30 million observations and native Windows execution remain untested. Older adapters are still on the earlier ingestion path. Further work includes direct ILO and FAO histories, an independently licensed mortality source and externally supervised replication.

## Version 7

macro.py verifies 35 files in macro.json before running the ICP, OECD and GEP adapters. The upgrade path copies a locked version 6 database and applies macro.sql to the copy. The replay path attaches the supplied database read-only and reconstructs the new observations in memory using the same area dimension. It compares decoded signatures and metadata independently of their surrogate identifiers. macro.sql adds forecast and currency screening to audit_pairs and real GDP growth to distribution_check. The Rust client requires SQLite user_version 7.

macro_studies.py generates nine tables. raw_ranks.py checks decimal values in the supplied cohort directly against ICP JSON. verify.py additionally builds the cohort and counts order reversals using integer comparisons in SQLite.

## Version 8

gird_v8.py verifies the files in v8.json, copies the locked version 7 database and applies v8.sql. The adapters wdi.py and primap.py yield the same tuple as the version 7 adapters. Catalog rows record the original producer and whether WDI is a compilation or a redistribution channel. v8.sql sets SQLite user_version 8, adds the two families to the audit rules and extends distribution_check with infant mortality, population, GDP growth and CO2 comparators. The Rust client requires user_version 8. See [V8.md](V8.md).

## Version 9

extension.py holds the build and replay machinery shared by gird_v8.py and gird_v9.py: digest checks, vintage and route rows, the common observation contract, catalog profiles and field-by-field replay. gird_v9.py loads 55 ILO snapshots from v9.json onto the locked 0.8 database. v9.sql sets user_version 9, adds ILO to the audit rules with a forecast rule read from the edition year in the label, and extends distribution_check with ILO and WDI labour series. The Rust client requires user_version 9. See [V9.md](V9.md).
