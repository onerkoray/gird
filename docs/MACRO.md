# Measuring revisions in international benchmarks and outlooks

## ICP

The World Bank International Comparison Program API files represent the 2005, 2011, 2017 and 2021 rounds. The four tracks correspond to GDP, actual individual consumption, health and education. Each track contributes four edition records. GDP uses code 100000 in the first two rounds and 1000000 in the last two. The other codes are 9020000, 9080000 and 9120000. The 2005 health and education labels differ from later labels. No same-year revisions use that round.

Nominal publication years 2008, 2014, 2020 and 2024 order full rounds. The API files are later snapshots. Their update dates are stored in metadata. Interpret the clock as an edition ordering convention. An as-of result cannot certify which exact file bytes were available on a given date. Only the 2011 and 2017 benchmark years occur in two consecutive rounds. Intermediate and extrapolated parities add coverage without creating same-year revisions.

| Suffix | Source class | Interpretation |
|---|---|---|
| PPP | PPPGlob | Local currency per international dollar. Held for currency review across editions |
| PPP_PC | PCAP.PP | PPP-based expenditure per person |
| PPP_TOTAL | PP.CD | PPP-based expenditure in billions |
| PLI | PX.WL | Price level index relative to a world average of 100 |
| USD_PC | PCAP.CD | Market-rate expenditure in US dollars per person |
| USD_TOTAL | CD | Market-rate expenditure in billions of US dollars |

The source's current-dollar values are compared within a reference year. A PLI change can reflect the normalization. A PPP change can involve a currency redenomination. The revision policy for direct parity series blocks automatic comparisons. For per-person PPP values X, Y and corresponding market-rate values A, B, the accounting split is

~~~text
market component     = (B - A) * (X/A + Y/B) / 2
conversion component = (Y/B - X/A) * (A + B) / 2
~~~

The sum equals Y minus X up to rounding. The conversion term uses an implied ratio. It cannot isolate the effects of prices, exchange rates, population revisions or statistical methods. Missing market observations leave both terms blank. The comparator set for ranks only requires the two PPP observations.

Within each category and benchmark year, ranks use descending values and average ties. A pair is reversed when the product of its two signed differences is negative. The denominator excludes ties at either endpoint. The primary robustness exercise fixes membership across eight category-year comparisons. Each economy is removed once from all comparisons. The resulting range describes influence. Pair counts cannot be treated as independent binomial observations. No inference about service quality follows from expenditure ranks.

Argentina and Guyana have 2011 GDP but no 2011 values for consumption, health or education in either round, so they leave the fixed sample of 171 economies. Using every economy present in all four 2017 categories in both rounds (173), the 2017 shares are 1.94% for GDP, 3.21% for individual consumption, 5.73% for health and 7.82% for education, each out of 14,878 untied pairs. The ordering of the four categories does not change.

Earlier work studied the same mechanism from other angles. Johnson, Larson, Papageorgiou and Subramanian (2013, *Journal of Monetary Economics* 60(2), 255–274) show that growth rates differ across Penn World Table versions built from similar data. Deaton and Aten (2017, *American Economic Journal: Macroeconomics* 9(1), 243–264) trace the gap between ICP 2005 and ICP 2011 to the linking of regions. GIRD does not explain revisions. It records which pairwise comparisons change and keeps every value traceable to the publisher's file.

## OECD Economic Outlook

The six fixed SDMX flows EO-114 through EO-119 cover November 2023 to June 2026. EO codes preserve OECD measure names. GDPV, CPV, ITV, XGSV, MGSV and PGDP growth fields use annual percentage changes. UNR uses percent of the labour force. CBGDPR and GGFLQ use percent of GDP. Each vintage has an independent query for its GDP column against the same publisher. The comparison covers 16,374 original rows, including aggregates excluded from the research panel. This checks extraction consistency. Both queries can inherit the same upstream error.

Country comparisons retain the base period, methodology, price basis, currency and adjustment in the signature. A changed signature can substantially reduce the eligible cohort. The published precision in the API can exceed display precision. Five nonzero values below the fixed-point resolution remain in the quality ledger with parsed decimal strings.

## World Bank Global Economic Prospects

The selection covers 34 January and June publication windows from 2010 through 2026. The 2000–2009 annual summaries use different layouts and publication conventions and are outside this release. The parser selects named calendar-year rows from the first page of each GDP summary. The sample includes 19 economies over the entire period and a world aggregate. Available economies vary. This selection excludes ambiguous fiscal-year lines and cannot stand in for an all-country workbook.

The first consecutive year sequence gives levels of annual growth. Repeated header years identify the separately printed percentage-point differences. A fixed font mapping decodes January 2018. Locators reference the PDF member, page, Poppler text line and printed area. Poppler 25.03.0 was used. Other versions can change line numbering. No PDF text extraction is needed for SQLite restoration.

The printed-change audit joins the immediately preceding edition on the same geography and year. It retains 997 exact matches, three discrepancies of 0.1 percentage point and 20 missing prior cells. Rounding is plausible and unconfirmed. Neither printed differences nor missing levels are imputed. The world aggregate appears in the reconciliation and stays outside country rankings.

## Forecast comparisons

The historical view omits GEP and EO observations for years at or after the earlier edition year. The horizon file deliberately includes projections and current estimates. For each adjacent pair it reports signed and absolute mean changes across matched positive M49 areas with matching signatures and no quality hold. Horizon equals earlier publication year minus target year. A negative value indicates a future target. The convention cannot certify a final release.

The cross-publisher exercise compares IMF spring, OECD May or June and World Bank June outlooks within the 2024, 2025 and 2026 publication windows. Each target uses only complete six-cell cases for the chosen endpoints. The aligned subsample additionally requires within-publisher signature stability. For sensitivity thresholds of 0, 0.1 and 0.25 percentage point, all three absolute differences must strictly exceed the threshold. A common sign counts as agreement. Otherwise a directional case is mixed. Smaller changes stay indeterminate. Editions can use different calendars, information sets, conventions and shared inputs. These descriptive results do not establish relative forecast accuracy or unbiasedness.
