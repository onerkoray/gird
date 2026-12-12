# Benchmark register

Run `gird benchmarks` for the embedded regression checks. From the source root run `python analysis.py ../data/gird.sqlite output/tables` for the inherited estimates. Numeric column labels in wide tables are edition IDs, mapped in releases.csv.

| Question | Output | Scope |
|---|---|---|
| Does edition choice affect growth ranks? | pwt_ranks, growth_africa, growth_asia | Extension of [Johnson et al. (2013)](https://dspace.mit.edu/entities/publication/a7b3962a-4a47-400b-925d-fde6a0401f66). Annualized log growth is 100 × log((rgdpna/pop)2010 ÷ (rgdpna/pop)1990) / 20. Seven matched editions from 8.0 to 11.0, IDs 522–528 |
| How far did historical debt stocks move? | ids_africa, ids_by_year, ids_sensitivity | Total external debt DT.DOD.DECT.CD. Compare 2015–2017 to the 2018 file, 2018 to December 2019, and 2019 to January 2021. Endpoint December 2024. Sensitivities hold membership fixed or omit the largest absolute change per year. Never sum stocks over years or infer hidden borrowing |
| How much did China's fossil emissions change? | china_fossil, carbon_population_scenario | GCP 2024v18, 2025v15, 2026v11. National fossil totals exclude land-use change. The paired WPP accounting scenario has a separate interpretation |
| Did the poverty line or the publication change? | poverty_world | Same-day comparison of USD 2.15 at 2017 PPP and USD 3.00 at 2021 PPP. The difference combines basis, line and other processing changes. Across rows follow a single column for within-basis revisions |
| Are past mortality classifications stable? | mortality_2020, mortality_transitions | IGME medians cross 25 under-five or 12 neonatal deaths per thousand. Equality meets the threshold. Interval separation is descriptive. No posterior probability is inferred |
| Can distribution explain apparent disagreement? | mortality_lineage, shared_input_comparison | SDG against earlier IGME snapshots, with a separate shared-input UN WPP comparison |
| Do ranks and categories survive a model update? | ranking_and_churn | Matched 2015 values for the V-Dem indices and disposable-income SWIID Gini |
| How does the revision distribution change with horizon? | weo_revisions, weo_orthogonality | IMF fall releases. See the measurement protocol for samples, tests and adjustment |

Coverage, releases, exclusions and quarantine complete the 20-file table set. These are original archive experiments. None is certified as an exact replication of a published article. The 31 embedded tests lock cells and selected counts, not every table estimate.

## Additional experiments

Run `python studies.py ../data/gird.sqlite output/tables` to add the 13 version 6 tables. The earlier three-release carbon experiment is intentionally frozen. The new carbon tables cover all nine releases.

| Files | Interpretation |
|---|---|
| carbon_2020_all_vintages, carbon_window_detail | Complete cases and the selected 2020 sample |
| carbon_window_sensitivity, carbon_all_windows, carbon_years | Thresholds, opening release combinations and 11 reference years |
| growth_common, growth_order | Fixed common cohort for PWT and MPD, rank correlations and reversals |
| edgar_2020, ucdp_coverage | Matched emission estimates and explicit zero counts by source edition |
| release_calendar, edge_coverage | Publication bounds and the full matched, entered and dropped key ledger |
| quality_holds, source_checks | Flagged observations and source reconciliations |

## Benchmark rounds and outlooks

Run `python macro_studies.py ../data/gird.sqlite output/tables`. See [design](../docs/MACRO.md).

| Files | Scope |
|---|---|
| icp_pair_detail, icp_rank_changes | Category-specific pairs, symmetric decomposition, Kendall and Spearman measures |
| icp_balanced, icp_leave_one_out | Fixed 171-economy sample and one exclusion at a time. NONE marks the complete cohort |
| gep_reconciliation, gep_exceptions | All printed differences and the subset without an exact match. Integers ending in _n are billionths |
| growth_direction_detail, growth_direction_sensitivity | Three-publisher windows and sensitivity to matching and thresholds |
| outlook_horizons | Mean and mean absolute adjacent revisions per series, edition pair and horizon |
