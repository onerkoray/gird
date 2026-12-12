# Validation record

## Research snapshot 0.9.0 · 12 December 2026

The 0.9.0 distribution records 160 validation checks, 43 SQL benchmarks, 41 Python tests and five Rust tests. The logs are in the offline package under `checks/`. Its SHA-256 manifest covers 439 files. The Windows x64 client passed all 43 benchmarks against the packaged SQLite database.

The GitHub workflow runs source tests without downloading the snapshot. To check the full data, follow the [reproduction guide](REPRODUCE.md) and run the verifier against the local database and Parquet mirror.

## Historical results for 0.7.0

| Exercise | Result |
|---|---|
| Rust 1.90 on Linux x86-64 | Five unit tests passed. Clippy passed with warnings denied |
| Python 3.12 | 26 unit and contract tests passed |
| Client | 31 embedded SQL checks and 24 CLI checks passed |
| Current extension | 35 file hashes checked. All 149,713 new cells replayed with locators and decoded metadata |
| Published comparisons | 16,374 OECD GDP values agreed across queries. 997 of 1,000 comparable GEP differences matched exactly |
| Benchmark ranks | Independent decimal reader confirmed all eight order counts and 1,368 leave-one-out counts. SQL independently reproduced full-sample counts |
| Snapshot verifier | 145 checks passed including DuckDB integer moments for all 119 series and earlier Statsmodels diagnostics |
| Offline reconstruction | Parquet restored to SQLite with all 16 logical table identities verified |
| Recalculation | All 42 CSVs regenerated from the restored database and matched byte for byte in the test environment |

The Windows x64 executable was cross-compiled and its imports inspected. Native Windows execution was not tested for 0.7.0. The earlier 23-file sample audit in source_audit.csv belongs to version 6. The version 7 raw replay covers only the new inputs. No independent external review has taken place. See the checks folder in the combined distribution for logs.
