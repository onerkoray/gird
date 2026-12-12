> Historical reference for schema 4 only. Consult ARCHITECTURE.md and VINTAGES.md for current views.

# Codebook · schema 4

## Core tables and scales

| Table | Meaning |
|---|---|
| area | m49 is a legacy column name for the internal geography key. Positive values follow the captured UN M49 list. Negative values are local keys only. iso is the project display code. geo_type distinguishes m49_member, special_territory and aggregate. |
| vintage | id is opaque. family is an acquisition stream, label identifies the edition, period preserves available date resolution, url and sha256 identify the upstream bytes. |
| route | track and seq define a curated order. edges joins adjacent selected releases. Time intervals between edges vary. |
| obs | Primary key (series,m49,yr,vid). yr is the reporting year, or final survey year for MPI. raw preserves source text. nano is the analysis value multiplied by one billion and rounded half-even. sig and meta reference dictionaries. lower_raw and upper_raw are the published bounds or missing codes. |
| signature | flags preserves the original dimension JSON. hard_sig excludes three contextual fields. attr_sig holds Nature, Location and Observation Status in that order. loc is retained to enforce a narrow equivalence rule. |
| metadata | info holds JSON with source, geographic name, footnotes or survey information as available. A changed string alone cannot determine why a value moved. |
| archive | Four OPHI retrospective tables. Keys are vid and sheet_row. first_issued is the survey’s original publication label. H and A are percentages. residual_n is the signed difference from H×A/10000 scaled by 1e9. review uses unrounded decimals and an absolute tolerance of 0.001. |

TSV files are headerless, UTF-8, tab separated. File columns follow the corresponding SQL table in schema.sql, excluding generated columns. Linked Parquet tables include generated columns. Parquet stores the seven physical tables. Use SQLite for derived views. For evidence.locator use the source register alongside the following rules.

| Source | Locator and measures |
|---|---|
| PIP | Zero-based response array index. Raw fractions are converted to percent. PIP_headcount, poverty_gap and poverty_severity names include PPP year and income or consumption. LINEUP and GROUP contain only 2022 headcount percentages. |
| IGME | A1-style median cell on the country worksheet. Adjacent rows are lower and upper bounds. NMR, U5MR and IMR are rates per thousand live births. ND and U5D are numbers of deaths. ND is included within U5D. |
| WEO | Cell on the sheet named by the series. ngdp_rpch real GDP growth, pcpi_pch CPI inflation and bca_gdp_bp6 current account balance relative to GDP, in percent. |
| SDG | ObservationID in the named CSV member. View evidence for unit, series description, source text, reporting period and notes. Multi-year periods can occur. |
| HDRO | Logical CSV row including header, then column name. HDI is an index, LE life expectancy, MYS mean schooling and EYS expected schooling are years. |
| GCP | CSV row and Total column. Fossil CO₂ in megatonnes, with separate treatment of missing and zero values. |
| MPI | Sheet 1.1 cell. G is the index, H the headcount percentage, I intensity in percent. Entire survey window remains in flags. Archive 8.1 uses F–H in 2023/24 and G–I in 2025/26. |

## Key views

* evidence resolves a fact to the source and contextual fields. Filter by iso, yr, family and series.
* matched joins edition pairs without filling missing years. adjacent gives state. aligned means exact signature equality and hard_match means supported comparison under contextual rules. changes keeps revised values only. delta is later minus earlier in the native unit. For percentages, delta is in percentage points.
* poverty covers consecutive survey publications. poverty_endpoints compares September 2025 and September 2026. Filter aligned=1 in either. survey_turnover distinguishes replacement of the survey or period from a revision to the same MPI survey.
* mortality_history includes all selected NMR and U5MR steps. mortality retains the last step. disjoint uses strict non-overlap in either direction, crossed tests the median against the SDG reference, outside_prior_ui tests the later point against the earlier bounds. No indicator is a significance test.
* historical_growth compares two fall publications, one and two years after the observation year. beyond_half requires both absolute growth rates to be at least 0.5 percentage points from zero.

The coverage-loss export conditions on series present in both releases. The snapshot registry and coverage file show series availability. An observation can enter or leave a panel without generating a revision. Missing numeric values are never imputed by GIRD.
