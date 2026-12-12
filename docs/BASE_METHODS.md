> Historical protocol for the 0.4.0 archive. Legacy commands require the original release.

# Research protocol and source credits · 12 December 2026

## Scope and time

This exploratory release compares two publications of a quantity at a fixed reference period and geography. It records both source text and fixed-point analysis values. Selection is purposive. Neither catalogue completeness nor uniform intervals between editions is assumed. Some tables are extracts, and some are retrospective compilations. The country panel and the 2022 world benchmark have separate denominators.

There are 153 edition entries on 17 tracks with 136 directed edges, including the four retrospective tables stored separately. An edge links consecutive selected editions on a track. It cannot jump over a missing record in a selected intermediate edition. The 2020 to 2022 IGME edge spans an unavailable 2021 edition and must not be annualised. The source register identifies the exact files. One file can contain multiple editions, and a single edition can be distributed via several channels.

## Data sources and transformations

1. World Bank, [Poverty and Inequality Platform](https://pip.worldbank.org/). Separate 2017 PPP at USD 2.15 and 2021 PPP at USD 3.00. The September 2025, March 2026 and September 2026 APIs provide survey data, the 2022 fill_gaps=true country series and 2022 pip-grp aggregates. National rows only for the two country streams. Out of 217 economy codes in the last 2021 PPP line-up, 63 are classified as survey, 87 extrapolation, 20 interpolation and 47 CMD estimation. These are source labels. The line-up cannot be counted as 217 surveys. Published world and regional totals are used directly and can overlap. Older attempts for 2022–2025 version IDs returned HTTP 500. The earlier papers in the world benchmark remain available.
2. UN Inter-agency Group for Child Mortality Estimation via UNICEF Data, [under-five](https://data.unicef.org/resources/dataset/under-five-mortality-data/) and [neonatal](https://data.unicef.org/resources/dataset/neonatal-mortality-data/) workbooks. Use the internal update date, not the upload path. A header such as 2022.5 maps to 2022. Rate coverage includes 2018, 2019, 2020, 2022, 2023, 2024 and 2025 editions for U5MR and NMR. IMR has 2018–2020. ND has seven editions, U5D six. The 2022 workbook was updated in January 2023. The next three updates are dated March 2024, 2025 and 2026. In U5MR_deaths_2019.xlsx BS15 and BT15 both read 2017.5. Both columns are excluded pending clarification.
3. UN Statistics Division [Global SDG Indicators Database](https://unstats.un.org/sdgs/indicators/database/archive/). One late release per year in 2019–2023 plus the last selected After snapshot per named quarter from 2024 Q1 through 2026 Q3. Eighteen series, reference years 2000–2024. Exact slices are in prepare.py. Structurally absent flags in 2019 are marked separately. Numeric-only values are analysed. A producer listed in a row can also appear as a direct source elsewhere in this database.
4. Source: International Monetary Fund, [World Economic Outlook Historical Forecasts Database](https://data.imf.org/datasets/WEO), October 2026 workbook. The three variables and 74 edition columns are extracted without aggregate rows. Both historical and prospective values are retained. The screen excludes pairs if the reference year is the first edition year or later. It is a calendar proxy. The workbook does not supply country-specific historical estimates-start or SNA breaks. WEO values for later years include forecasts. No claim of finality is made. Read the [IMF usage terms](https://www.imf.org/en/About/copyright-and-terms), including conditions for commercial use.
5. Oxford Poverty and Human Development Initiative, [Global MPI](https://ophi.org.uk/global-mpi/2026), Tables 1.1 and 8.1 of the 2023–2026 releases. OPHI and UNDP participate in the global MPI programme. They are not treated as independent estimates of the same quantity. The annual national series is matched on survey and exact fieldwork window. The 1,883 retrospective rows retain their published codes, including NAR, without geographic remapping. They are used only for archive checks. They are not harmonised trends.
6. UNDP [Human Development Report Office](https://hdr.undp.org/data-center/documentation-and-downloads), complete time series of the 2021/22, 2023/24, 2025 and 2026 reports. Reference years start in 1990. The 2023/24 to 2025 HDI transition is conservatively blocked for the income basis change. Component series retain their native units. See the [2023/24](https://hdr.undp.org/sites/default/files/2023-24_HDR/hdr2023-24_technical_notes.pdf) and [2025](https://hdr.undp.org/sites/default/files/2025_HDR/hdr2025_technical_notes.pdf) notes.
7. Robbie M. Andrew and Glen P. Peters, Global Carbon Project fossil CO₂ emissions dataset [2024v18](https://doi.org/10.5281/zenodo.14106218), [2025v15](https://doi.org/10.5281/zenodo.17417124), [2026v11](https://doi.org/10.5281/zenodo.23667912), CC BY 4.0. Extracts use national totals from 1990 through the year preceding publication. The ingestion checks Zenodo file digests and SHA-256.
8. [UN M49](https://unstats.un.org/unsd/methodology/m49/overview/) supplies 248 area keys, 240 observed. Supplemental round-trip extracts restore TWN, WBG and KOS from WEO, RKS from IGME, and TWN and XKX from PIP. KOS/RKS are linked to the display key XKX. CHI is retained as a source-specific combined geography in PIP line-ups. No custom M49 number is inferred. Historical boundary changes are not reconstructed.

## Comparison rules

The strict screen requires equality of all signature keys. The contextual screen compares identical hard dimensions, with Nature and Observation Status recorded separately. Location changes are blocked except NA versus ALLAREA for SH_DYN_NMRT, a documented sensitivity choice for national neonatal totals. Attribution of a cause would require producer documentation. The stricter estimate is available in context-audit.csv. Codes alone cannot certify methodological continuity.

The panel contains 1,567,880 matched steps. Of these, 479,646 are numerical differences, 788,715 are unchanged, 65,629 have incompatible signatures, 1,254 have unverified poverty bases, and 232,636 are current or forecast comparisons. Changes include republications and small precision effects. Do not interpret this as a count of independent revisions or as an estimate of error. Compare native units only within a series.

For [SDG 3.2](https://sdgs.un.org/goals/goal3), count transitions between above the threshold and at or below it. Thresholds are 12 for neonatal and 25 for under-five mortality, per 1,000 live births. Sensitivity screens require both medians to be at least 0.5, 1 or 2 units away. Non-overlap of intervals, a later point outside earlier bounds and an absolute change are different diagnostics. No standard errors are inferred from overlapping releases. Match 2022–2025 IGME editions to 2023 Q4, 2024 Q4, 2025 Q4 and 2026 Q3 SDG labels respectively. All 37,412 available matches from 2000 onwards are within 0.05 per thousand. This checks dissemination and rounding only.

For endpoint survey poverty, the reference population is the matched sample. The sensitivity analysis changes the threshold, weights each geography equally, omits each geography in turn and resamples whole geographic clusters 2,000 times with replacement (seed 20261212). Ranges are order statistics 50 and 1950. They measure composition sensitivity, not population confidence or sampling uncertainty. Strict metadata matching additionally fixes the country name and comparable spell. The zero cutoff means any change. Other thresholds use greater than or equal to the stated absolute difference.

## Historical MPI discrepancy

The archive identity is MPI = H × A / 10,000 for components printed as percentages. Screen absolute residuals above 0.001, with cutoffs 0.0005, 0.005, 0.01 and 0.05 as sensitivity checks. These cutoffs were selected during exploration. Survey identity uses source country, survey name and year range. Match all 18 records labelled first published in 2010 to Alkire and Santos (2010), [OPHI Working Paper 38](https://ophi.org.uk/sites/default/files/2024-03/OPHI-wp38_with_note.pdf), Table 1.1, physical pages 73–76. Match PSE to the paper’s occupied Palestinian territories label. Compare each component on a fraction scale with a 0.0005 tolerance. Repetition of a discrepancy does not establish its origin. No value is silently replaced. See the enclosed research note.

## Reproduction and attribution

Retain the per-source credits and access terms. No blanket data licence is assigned. The supplied material is for research and review. The authors of the original sources have not endorsed the extracts or findings. Source manifests contain original URLs and byte digests. Historical UN ZIPs are external because of their size. The selected inputs are included and can be built offline.

```sh
python research/primary.py review-primary
python research/expand.py review-expanded
python research/supplement.py review-additional
python research/history.py review-history --cache archive-cache --download
python research/prepare.py review-core --cache archive-cache --download
python research/wp38.py
python research/independent.py review.sqlite
python research/parquet.py review.sqlite parquet-output
```

The first three commands replay bundled source files. The next two download missing archives or use a local cache. Remove --download for an offline cache. The five early files use year.zip filenames and the eleven newer ones use quarter IDs. A changed hash stops the replay. wp38.py needs Poppler pdftotext and downloads the pinned paper unless given a local PDF. independent.py uses openpyxl 3.1.5 to read 6,966 cells through a second implementation. parquet.py uses PyArrow 20.0.0 and checks every cell by reading each table back. The research note can be typeset using ReportLab and note.py with a parent directory containing inter/Inter_400Regular.ttf, inter/Inter_700Bold.ttf and merriweather/Merriweather_400Regular.ttf followed by a destination PDF path.
