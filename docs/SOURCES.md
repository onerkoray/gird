# Source credits and locks

The 0.4.0 credits and sampling rules are retained in BASE_METHODS.md. legacy.csv records the edition URLs and hashes. In the new collection, releases.json is the file-level authority. A two-file WPP edition uses the SHA-256 of the concatenated M and F hexadecimal digests in that order in vintage. Its manifest link is internal. validation.json locks the official workbook separately.

| Family | Credit and discovery | Material used |
|---|---|---|
| IDS | [World Bank debt publications](https://www.worldbank.org/en/programs/debt-statistics/publications) | Data sheets of 12 historical International Debt Statistics workbooks, 2017 through November 2026 |
| PWT | [Groningen Growth and Development Centre](https://www.rug.nl/ggdc/productivity/pwt/) and [release archive](https://www.rug.nl/ggdc/productivity/pwt/earlier-releases) | Penn World Table 7.1, 8.0, 8.1, 9.0, 9.1, 10.0, 10.01 and 11.0. Cite the version and Feenstra, Inklaar and Timmer (2015), [AER](https://doi.org/10.1257/aer.20130954) |
| WPP | [United Nations DESA Population Division](https://population.un.org/wpp/) through CRAN wpp2015, wpp2017, wpp2019 and [PPgp](https://github.com/PPgp/wpp2024) | Sex and age tables for three earlier releases. Annual population arrays for 2022 and 2024. See [date conventions](https://github.com/PPgp/wpp2022/blob/main/man/PopByAge.Rd) |
| UN reference | United Nations DESA Population Division, World Population Prospects 2024, Compact F01 Rev. 1, Estimates, CC BY 3.0 IGO | Columns L and AY for January population and under-five mortality. GIRD selects and rescales cells. The UN has not endorsed this work |
| V-Dem | [V-Dem Institute dataset archive](https://v-dem.net/data/dataset-archive/) and [vdemdata](https://github.com/vdeminstitute/vdemdata) | Core CSV 10, 11.1 and 12, commit-pinned R datasets 13 through 16. Cite each applicable release and its methodology |
| SWIID | Frederick Solt, [Standardized World Income Inequality Database](https://fsolt.org/swiid/), [Harvard Dataverse](https://doi.org/10.7910/DVN/LM4OWF) | 16 summary CSV files across versions 8.0 through 9.92. Dates are repository file publication dates |
| Geography | [UN Statistics Division M49](https://unstats.un.org/unsd/methodology/m49/overview/) | English region labels from the base snapshot. Antarctica has no continent assignment in this extract |

Source terms remain with the original providers. These transformations are the responsibility of GIRD. Cite individual upstream versions alongside the snapshot date and series names. Do not describe a software tag or a GIRD research note as a registered data DOI.

## Version 6 source register

expansion.json adds file-level URLs and SHA-256 digests for 20 edition records. For UCDP the main file lock in vintage points to GED. Metadata retains both GED and the official country-year workbook export where available. Auxiliary validation files are never counted as a second producer.

- Robbie M. Andrew and Glen P. Peters, Global Carbon Project fossil CO2 emissions dataset, distributed through Zenodo. The six additional releases are [2021v34](https://doi.org/10.5281/zenodo.5569235), [2022v27](https://doi.org/10.5281/zenodo.7215364), [2023v28](https://doi.org/10.5281/zenodo.10065794), [2023v36](https://doi.org/10.5281/zenodo.10177738), [2023v43](https://doi.org/10.5281/zenodo.10562476) and [2024v17](https://doi.org/10.5281/zenodo.13981696). Later releases are listed in BASE_METHODS.md.
- European Commission, Joint Research Centre, Emissions Database for Global Atmospheric Research (EDGAR). GHG emissions of all world countries, Publications Office of the European Union, [2023](https://doi.org/10.2760/953322), [2024](https://doi.org/10.2760/4002897), [2025](https://doi.org/10.2760/9816914), [2026](https://doi.org/10.2760/7717504). © European Union, respective years. The extracts retain CH4 and N2O by sector, standardize identifiers and rescale to fixed-point units. See the [publisher's source and licence statement](https://edgar.jrc.ec.europa.eu/report_2026) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The IEA-EDGAR fossil CO2 component has separate terms and is omitted.
- Uppsala Conflict Data Program, [UCDP Dataset Download Center](https://ucdp.uu.se/downloads/). GED versions 21.1 through 26.1 and OrganizedViolenceCY versions 24.1, 25.1, 26.1. Cite Sundberg, Ralph and Erik Melander (2013), Introducing the UCDP Georeferenced Event Dataset, Journal of Peace Research 50(4), 523–532, with exact versions used. Also cite Mert Can Yilmaz (2026), [UCDP OrganizedViolenceCY Codebook 26.1](https://ucdp.uu.se/downloads/organizedviolencecy/UCDP_OrganizedViolenceCY_Codebook_261.pdf). GIRD aggregates selected numeric fields and screens country identifiers. It does not distribute individual event records.
- Maddison Project Database [releases](https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/), University of Groningen. Cite each edition's original references, including Bolt and van Zanden for 2013, Bolt, Inklaar, de Jong and van Zanden for 2018, and Bolt and van Zanden for 2020 and [2023](https://doi.org/10.34894/INZBF2). The [2023 update paper](https://doi.org/10.1111/joes.12618) describes the latest methodology. GIRD selects records from 1900 onward, maps area labels and computes growth rates. When publishing country studies, consult the country-specific references in the source workbooks.

No upstream organization has reviewed or endorsed these transformations. Publication rights must be assessed per source and edition.

## Version 7 additions

- World Bank, [International Comparison Program](https://www.worldbank.org/en/programs/icp/data) and [program history](https://www.worldbank.org/en/programs/icp/history). API sources 71, 62, 78 and 90. The 16 files separate four expenditure categories in each round. The GIRD calculations, including order comparisons, are the authors' own.
- OECD, [Economic Outlook](https://www.oecd.org/en/publications/oecd-economic-outlook_16097408.html). SDMX flows DSD_EO_114 through DSD_EO_119, annual frequency. Six multivariate selections and six single-measure checks. © OECD, respective years.
- World Bank, [Global Economic Prospects](https://www.worldbank.org/en/publication/global-economic-prospects), January and June issues from 2010 through June 2026. GDP growth summaries in three archive files and four PDF downloads. © World Bank, respective years.

Exact retrieval URLs, file hashes, member names and identifiers are recorded in macro.json. Keep attribution with derived material. Original files retain the terms of their respective publishers. See [World Bank data terms](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets) and [OECD terms](https://www.oecd.org/en/about/terms-conditions.html). No publisher has reviewed or endorsed the derived comparisons.

## Version 8 additions

- World Bank, [WDI Database Archives](https://datacatalog.worldbank.org/search/dataset/0038555/wdi-database-archives), API source 57, versions 2000-04 to 2026-07 (one per year). © World Bank, [CC BY 4.0](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets). Each series keeps the credit of its original producer: UNESCO Institute for Statistics, ILO, UN Population Division, the UN Maternal Mortality Estimation Inter-Agency Group, UN IGME, IEA, FAO, IMF and the World Bank.
- Gütschow, J., Jeffery, M. L., Gieseke, R., Gebel, R., Stevens, D., Krapp, M. and Rocha, M. (2016), The PRIMAP-hist national historical emissions time series, [Earth System Science Data 8, 571–603](https://doi.org/10.5194/essd-8-571-2016). Data releases 2.2 to 2.6.1 on Zenodo, each cited by its own DOI in v8.json. CC BY 4.0.

See [V8.md](V8.md) for the selection rules and limits.

## Version 9 additions

- International Labour Organization, ILO modelled estimates (ILOEST), [ILOSTAT](https://ilostat.ilo.org/data/), CC BY 4.0. Unemployment rate, labour force participation rate and employment-to-population ratio, editions May 2017 to November 2023.
- Earlier ILO editions are read from the [DBnomics](https://db.nomics.world/) git archive of ILOSTAT, [dbnomics-json-data/ilo-json-data](https://git.nomics.world/dbnomics-json-data/ilo-json-data). Each GIRD vintage records the commit it was read from. DBnomics is maintained by CEPREMAP; it has not reviewed GIRD.

See [V9.md](V9.md).
