# Measurement protocol

## Design

A cell is identified by series, geography, reference year and edition. A revision is later minus earlier for a matched reference. A change between calendar years is a different estimand. The sample is selected from available archives. Coverage, counts of files, release frequency and counts of countries do not measure independence.

The A to E tags are working hypotheses about dominant production processes. A denotes administrative reporting and accounting. B covers survey estimates and gap filling. C identifies model-based reconstruction or standardization. D covers physical inventories. E denotes a forecast publication design and can overlap other mechanisms. No tag proves the cause of an observed change. PWT and HDRO are mixed. SDG channels without verified attribution remain unknown. No pooled ranking of mechanism effects is estimated.

## Geography and comparability

A positive geography key follows the captured M49 lookup. Supplemental keys and reported aggregates remain distinct. The benchmark uses contemporaneous country codes against a fixed modern region lookup, without reconstructing borders. SWIID country labels use a reviewed explicit mapping. Czechoslovakia, the Soviet Union and Yugoslavia are excluded. Identifier equality alone cannot establish historical boundary stability. Inspect exclusions.csv and quarantine.csv before inference.

The default revision view compares adjacent selected releases with compatible hard signatures. It cannot prove that measurement methods were constant. The 2019 to 2021 IDS break interrupts that track. The IDS endpoint experiment explicitly spans it. WPP uses separate date tracks. PWT output levels and V-Dem regime classes are excluded from generic differences. The reference workbook is a separate comparator. SDG rows remain available through panel and the lineage analysis.

## Estimators

**Forecasts.** For IMF fall editions define h as publication year minus reference year. Negative h is a forecast. The archive reaches two years after the reference date. The later comparator is the fall t+2 value, which is still revisable. No t+3 or t+5 observation is imputed. For h in {-2,-1,0,1} the revision is the comparator minus the earlier value. MR is its mean and MAR its mean absolute value, both in percentage points. The balanced panel requires all five cells per economy-year. Pairwise results use all available pairs. Neither requires every economy to appear in every year. Observations receive equal weight. Extreme inflation data remain in the sample.

**Orthogonality.** Following the question in [Mankiw and Shapiro (1986)](https://www.nber.org/papers/w1939), regress revision on a constant and the early value for news or the later value for noise. The joint null sets both coefficients to zero. Scores are grouped by economy and reference year, subtracting the intersection meat once. Inference uses an uncorrected two-way cluster sandwich and asymptotic chi-square with two degrees of freedom. Non-positive-definite covariance estimates are flagged. Bonferroni adjustment covers all 24 joint tests. verify.py checks coefficients, slope standard errors, joint statistics and probabilities using Statsmodels. The tests at negative horizons mix forecast errors and historical revisions. Shared shocks, relatively few years, influential outliers and incomplete information sets limit interpretation. Neither test identifies the underlying data process.

**Ranks.** Use midranks, Spearman correlation and Kendall tau-b. Compare matched country sets within a pair. PWT additionally holds membership fixed over seven editions. V-Dem ordinal churn counts category changes, including a change by one category. SWIID summary point estimates omit the multiple-imputation distribution. Rank movements can be driven by model changes or rounding. V-Dem latent levels can be rescaled. A retrospective classification change does not date a political event.

**Carbon and population.** Let C be fossil CO2 in million tonnes and P the 1 January population in millions. Split the change in C/P into (C1−C0)(1/P0+1/P1)/2 and (C1+C0)(1/P1−1/P0)/2. These terms sum exactly apart from floating-point error. GIRD pairs GCP 2024 with WPP 2022 and GCP 2026 with WPP 2024 as a designed sensitivity scenario for overlapping 1990–2021 cells. The annual denominator is a point-in-time choice. No GCP use of those particular population releases is implied. An under-five mortality probability multiplied by births would not recover observed annual under-five deaths.

**Redistribution.** For each SDG snapshot with 2020 under-five data, score earlier IGME releases by the fraction of matched areas within 0.050001 per thousand. Compare only releases from prior calendar months with at least 80 matching areas. Break ties using median absolute gap and then recency. Require at least 90% agreement and a ten percentage point lead over the runner-up. Otherwise report ambiguous. These exploratory thresholds accommodate rounding and should be varied before publication. The rule can detect consistency with a prior publication. It cannot prove a publication lag or a causal explanation. The direct WPP 2024 comparison uses the IGME 2023 edition published in March 2024 and is explicitly marked as potentially sharing inputs.

## Adapter specifics

- IDS retains three stock concepts in millions of current US dollars. Files with a counterpart dimension must identify the world. Empty cells stay missing. Reported zeros are retained. Years must precede the release year.
- PWT 7.1 rgdpch remains isolated. Later rgdpna is real output at constant national prices in millions, with a release-specific reference basis. Population is in millions. Six conflicting keys in 8.1 for Zimbabwe account for twelve quarantined rows, including duplicated population entries.
- WPP 2015, 2017 and 2019 sum both sexes across 21 age groups for 1990–2015 at five-year steps. Earlier 2017 age cells have missing components. The 2022 and 2024 arrays sum 101 ages and convert the package's year-end date to 1 January of the next year. Thousands become millions. Every retained 2024 January value is cross-checked in persons against the official workbook.
- V-Dem covers 1990 onward. Electoral and liberal democracy indices are bounded by zero and one. The four regime classes are ordinal. Retrospective model changes may alter the whole series.
- SWIID uses the two Gini summary measures on a 0–100 scale. For substantive inference use the original imputation draws and a prespecified uncertainty procedure.
