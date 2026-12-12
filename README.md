# Global Indicator Revision Database

**Research snapshot 0.7.0 · 12 December 2026**

GIRD follows estimates for a fixed place and reference year across successive publications. The Rust client queries a local SQLite database in read-only mode. The Python modules handle acquisition, statistical analysis and Parquet conversion. Source locks and observation locators let researchers challenge individual estimates.

The version 9 panel contains 6,929,788 observations across 147 series and 13 domains. It tracks 369 edition records in 38 sequences with 331 adjacent edges. Version 9 adds 55 snapshots of the ILO modelled estimates, recovered from the DBnomics git archive; see [docs/V9.md](docs/V9.md). Version 8 adds 27 annual editions of the World Bank WDI Database Archives (education, labour, energy, environment, food and trade among them) and 10 PRIMAP-hist emission releases; see [docs/V8.md](docs/V8.md). The distributed 0.7 snapshot holds 3,482,856 observations across 119 series. These include separate category files from the same publisher. The 17 publication families outside the SDG channel can share institutions, data and models. SDG redistributions account for 973,367 observations. A separate UN reference table holds 17,316 rows.

## Research result

Of 14,535 pairs of economies, 1,137 changed order between the two ICP estimates of 2017 education expenditure per person. For GDP per person, 272 pairs changed order. Both measures use PPP-based values for the same 171 economies. Removing any one economy moves the education minus GDP gap between 5.51 and 6.07 percentage points. The full-sample gap is 5.95 points. Argentina and Guyana lack 2011 values for three of the four categories and are outside the fixed sample; see the study design for the 173-economy result. See [the study design](docs/MACRO.md) and Research Note 04 in the full distribution.

## Build versions 8 and 9 locally

The version 8 build needs only the Python standard library and the published 0.7 database.

~~~sh
python fetch_v8.py ../inputs-v8                       # WDI archive (World Bank API) and PRIMAP-hist (Zenodo)
python gird_v8.py ../data/gird.sqlite ../inputs-v8 --upgrade-to ../data-v8/gird.sqlite
python gird_v8.py ../data-v8/gird.sqlite ../inputs-v8 # replay every new row against the build
python v8_studies.py ../data-v8/gird.sqlite ../data-v8/tables
python fetch_v9.py ../inputs-v9                       # ILO snapshots (DBnomics git archive)
python gird_v9.py ../data-v8/gird.sqlite ../inputs-v9 --upgrade-to ../data-v9/gird.sqlite
python v9_studies.py ../data-v9/gird.sqlite ../data-v9/tables
~~~

The World Bank API does not promise byte-identical responses over time. Keep the downloaded WDI files: v8.json locks their SHA-256 digests. PRIMAP-hist files come from Zenodo and are also checked against the publisher's MD5.

## How GIRD relates to existing archives

Publishers keep their own histories. The World Bank's WDI Database Archives hold earlier WDI releases, and ALFRED keeps vintages of mostly United States series. Each covers one publisher. GIRD joins editions from several international producers in one schema. Every observation stores the SHA-256 of its source file and a locator inside it, so a single value can be checked against the file it came from. Comparisons across producers follow written admission rules rather than code-name matches.

## Use the combined distribution

The repository lives in the source folder. Its siblings are data, inputs and parquet. Run START.cmd from the extracted root on Windows x64. The following examples use PowerShell from the data folder. On Linux x86-64, use ./gird in place of .\gird.exe.

~~~powershell
.\gird.exe benchmarks
.\gird.exe revisions ICP_GDP_PPP_PC CHN 2017
.\gird.exe compare-producers growth USA 2025
.\gird.exe triangle GEP_GDP WLD 2020
.\gird.exe as-of EO_GDPV_ANNPCT JPN 2025 2025-06-30
.\gird.exe history GCP_FOSSIL_CO2 CHN 2020
.\gird.exe explore --domain debt --top-revisions 10
.\gird.exe compare-producers mortality EGY 2020
~~~

The revisions command exposes every adjacent matched pair and its decision. The explore command restricts the sample to admitted historical changes for one series. An as-of query respects release precision, preserves missing cells and cannot reconstruct a publisher's exact real-time information set. The triangle displays recorded values, including projections. See [vintage rules](docs/VINTAGES.md). Commands write tab-separated output. To select another snapshot, put --db PATH before the command.

## Reproduce the results

Use CPython 3.12 in a clean environment and Rust 1.90 or a compatible toolchain. Run from this source directory. Only the optional source replay of the PDF files requires Poppler pdftotext on PATH. Installing dependencies can require network access. The prebuilt client is self-contained.

~~~sh
cargo test --locked
cargo build --release --locked
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python cli_check.py target/release/gird ../data/gird.sqlite
python verify.py ../data ../parquet
python raw_ranks.py ../inputs ../data/tables
python macro.py ../data/gird.sqlite ../inputs
python restore.py ../parquet rebuilt.sqlite
python analysis.py rebuilt.sqlite output/tables
python studies.py rebuilt.sqlite output/tables
python macro_studies.py rebuilt.sqlite output/tables
python columnar.py rebuilt.sqlite output/parquet
~~~

On Windows use target/release/gird.exe. Choose unused database and Parquet output paths. Restoration verifies all 16 logical table digests. SQLite page layouts may differ. raw_ranks.py requires only the Python standard library. It checks the supplied cohort directly against the ICP files. See the [acquisition guide](docs/REPRODUCE.md) for versioned migrations.

## Query Parquet with DuckDB

~~~sql
SELECT iso, yr, label, value, unit
FROM read_parquet('../parquet/facts/**/*.parquet', hive_partitioning=true)
WHERE producer='WB_ICP' AND series='ICP_GDP_PPP_PC'
  AND iso='CHN' AND yr=2017
ORDER BY period;
~~~

## Evidence and reuse

See the [architecture](docs/ARCHITECTURE.md), [earlier methods](docs/METHODS.md), [source credits](docs/SOURCES.md), [experiments](benchmarks/README.md) and [validation](docs/VALIDATION.md). The archive is a selected research sample. It has no registered GIRD DOI, external peer review or institutional endorsement. Preserve the underlying publishers' credits, terms and version identifiers. No blanket licence is granted over third-party materials.
