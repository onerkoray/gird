# Global Indicator Revision Database

<!-- project-logo -->
<img src="brand/logo.svg" alt="GIRD logo" width="72">

[![Snapshot contracts](https://github.com/onerkoray/gird/actions/workflows/contracts.yml/badge.svg)](https://github.com/onerkoray/gird/actions/workflows/contracts.yml)
[![Code license](https://img.shields.io/badge/code-Apache--2.0-blue)](LICENSE)
[![Cite GIRD](https://img.shields.io/badge/cite-CITATION.cff-28766a)](CITATION.cff)

**Research snapshot 0.9.0 · 12 December 2026**

GIRD follows estimates for a fixed place and reference year across successive publications. The Rust client queries a local SQLite database in read-only mode. The Python modules handle acquisition, statistical analysis and Parquet conversion. Source locks and observation locators let researchers challenge individual estimates.

## Explore the public data

[Open the dashboard](https://gird.korayoner.dev/) · [Download R8 ZIP (12.8 MB)](https://zenodo.org/records/25162320/files/GIRD-0.9.0-main-r8.zip?download=1) · [Source credits and reuse terms](https://zenodo.org/records/25162320/files/GIRD-0.9.0-main-r8-NOTICES.txt?download=1)

The R8 release contains 2,156,714 annual observations across 81 series and 155 edition records. The ZIP contains CSV files for the dashboard’s local reader. The full SQLite snapshot described below is a separate distribution. IMF WEO is excluded from R8.

Cite [Öner, Koray (2026). Global Indicator Revision Database (GIRD) — selected series, 0.9.0 revision 8. Zenodo. DOI 10.5281/zenodo.25162320](https://doi.org/10.5281/zenodo.25162320) and the original editions used. Keep the component-specific notices with the data.

GIRD 0.9.0 source code · Software Heritage [`swh:1:rev:cc96972da0fffc060a7b24a84cdf67b675e71bcc`](https://archive.softwareheritage.org/swh:1:rev:cc96972da0fffc060a7b24a84cdf67b675e71bcc/)

## Start with the source

This repository contains the read-only client, acquisition and analysis code, source manifests, documentation and tests. The SQLite database, Parquet files, publisher inputs and prebuilt applications are distributed separately.

With Rust 1.90 or newer, run the client tests and view the available queries without downloading the data.

~~~sh
cargo test --locked
cargo run --locked -- --help
~~~

With a version 9 database, compare the estimates of unemployment in South Africa for 2019. Set the database path to your local copy.

~~~sh
cargo run --release --locked -- --db ../data/gird.sqlite compare-producers unemployment ZAF 2019
~~~

The two channels can repeat the same estimate. For example, the June 2019 WDI edition matches all 5,022 comparable unemployment observations in the February 2019 ILO snapshot. See the [lineage method](docs/V9.md) before treating estimates as independent.

## Snapshot coverage

| Observations | Series | Domains | Edition records | Analysis tables |
| ---: | ---: | ---: | ---: | ---: |
| 6,929,788 | 147 | 13 | 369 | 46 |

Of the 369 edition records, 365 have observations in the panel. The four MPI8 records for 2023–2026 have no linked observations. The edition records form 38 sequences with 331 adjacent edges.

[Version 9](docs/V9.md) adds 55 snapshots of ILO modelled estimates from the DBnomics Git archive. [Version 8](docs/V8.md) added 27 WDI archive editions and 10 PRIMAP-hist releases. The ICP result below uses the earlier, fixed research sample.

## Research result

Of 14,535 pairs of economies, 1,137 changed order between the two ICP estimates of 2017 education expenditure per person. For GDP per person, 272 pairs changed order. Both measures use PPP-based values for the same 171 economies. Removing any one economy moves the education minus GDP gap between 5.51 and 6.07 percentage points. The full-sample gap is 5.95 points. Argentina and Guyana lack 2011 values for three of the four categories and are outside the fixed sample; see the study design for the 173-economy result. See [the study design](docs/MACRO.md) and Research Note 04 in the full distribution.

## Build versions 8 and 9 locally

The version 8 build needs only the Python standard library and the locked 0.7 database.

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

In the full offline package, the repository files are under `source/`. Its siblings are data, inputs and parquet. Run START.cmd from the extracted root on Windows x64. The following examples use PowerShell from the data folder. On Linux x86-64, use ./gird in place of .\gird.exe.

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

See the [architecture](docs/ARCHITECTURE.md), [earlier methods](docs/METHODS.md), [source credits](docs/SOURCES.md), [experiments](benchmarks/README.md) and [validation](docs/VALIDATION.md). The archive is a selected research sample. The Zenodo DOI identifies the R8 selection only. The archive has no external peer review or institutional endorsement. Preserve the underlying publishers' credits, terms and version identifiers. No blanket licence is granted over third-party materials.
