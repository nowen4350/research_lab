# Was the Thai surge new production or a change of buyer?

**We found a real increase in Thai window-machine production in 2025. It explains only part of the change in worldwide factory export sales.** Split-system units went the other way. In January–October 2026, Thai export sales of window machines fell while US arrivals of Thai self-contained equipment kept rising. A timing model can reconcile those series, but it can also reconcile the wrong years.

[US totals](cooling.md) · [Factory ledger](factories.json) · [US tariff lines and matching results](tariff.json) · [Shipment algorithm](shipment_matching.py) · [Origin evidence](chains.md)

## Three views of the same question

**Customs on the two sides.** In 2025 the US recorded 5,066,235 Thai-origin machines in 841510, up 2,188,240. The [mirror and worldwide tests](export-protocol.md) remain **open**. [Thai-reported exports](commerce.json) have estimated counts for 2024 and no qualifying count unit for 2025. The 24 annual requests also cover Japan, Korea, Malaysia, Mexico and Vietnam. Empty or estimated observations fail the corresponding support check. Thai-reported equipment export mass to the US rose from 117.13 to 169.53 thousand tonnes. Thai imports of compressor mass from China rose from 117.85 to 147.64 thousand tonnes. The categories include other uses. There is no verified shipment or bill of materials linking the two.

**Factory survey.** Thailand's [early report, p. 17](https://www.oie.go.th/assets/portals/1/files/monthly_report/anualreport2025_outlookfor2026.pdf#page=17) suggested a 6.2% decline in 2025 air-conditioner production. The [later industrial index report](https://www.oie.go.th/assets/portals/1/files/industrial_article/ProductionSituation_year2025_en.pdf#page=1) shows an 8.05% fall with a shift in equipment size. We knew both before recording the [three condenser tests](factory-protocol.md). All passed, including a decline in the following ten months. These are weakly surprising results. The window series was explored after the lock.

[Thailand's Office of Industrial Economics](https://i.index.oie.go.th/industrialStatisticsReport.aspx) publishes monthly counts in TSIC 28191. [Extraction](factories.py) checks labels and units, converts Thai Buddhist years and preserves missing values. Three series have 46 months from January 2023, window machines have 43 from April 2023, all ending October 2026. Four measures each give 724 observations. Each row below is separate. Indoor and outdoor units can belong to the same system.

| Product | 2025 production change | 2025 export sales change | Jan–Oct 2026 production change | Jan–Oct 2026 export sales change |
| --- | ---: | ---: | ---: | ---: |
| 010 split condenser | −1,193,802 | −550,238 | −71,868 | +50,788 |
| 020 split fan coil | −1,227,477 | −445,790 | −310,881 | −210,941 |
| 030 compressor | +577,684 | +653,791 | +1,196,018 | +1,446,776 |
| 040 window | +1,696,502 | +2,244,792 | −1,405,446 | −1,239,426 |

Window production rose from 5,976,232 to 7,672,734. Worldwide export sales rose from 4,949,950 to 7,194,742. In each year define an unassigned balance as production plus opening stock minus domestic sales, export sales and closing stock. Changes then give the following decomposition in items.

| Contribution to export growth | Items |
| --- | ---: |
| Additional production | +1,696,502 |
| Smaller stock build, from 1,259,001 to 464,780 | +794,221 |
| Lower domestic sales | +36,911 |
| Change in unassigned balance, from −282,757 to +85 | −282,842 |
| **Change in reported export sales** | **+2,244,792** |

The unassigned amount may reflect reporting scope, timing or revisions. With that much unaccounted for, treating the change as a clean measure of newly available export capacity would be unsafe. January–October window exports then fell from 5,977,751 in 2025 to 4,738,325 in 2026.

**US product detail.** The [US tariff schedule, ch. 84, p. 31](https://learning.usitc.gov/hts-docs/documents/Chapter%2084.pdf#page=31) splits the self-contained heading into 3040, 3060 and 3080 around the 2.93 and 4.98 kW boundaries. Suffix 6000 covers other machines with cycle reversal and 9000 the remainder. [The tariff comparison](tariff-protocol.md) predicted the self-contained classes accounted for more than 90% of the Thai increase. They went from 2,836,961 to 5,012,200, **99.4% of the increment**. The other predictions failed. The ten-month figure then rose 444,286 to 5,308,327 despite the drop in Thai factory exports. Thailand represented 75.2% of non-Chinese self-contained arrivals, below 80%.

| US imports, Jan–Oct 2026 | All items | From China | Chinese share | Separate opening stock needed |
| --- | ---: | ---: | ---: | ---: |
| 8415103040 | 4,733,497 | 295,600 | 6.2% | 32,348 |
| 8415103060 | 2,523,415 | 333,267 | 13.2% | 37,053 |
| 8415103080 | 487,521 | 56,599 | 11.6% | 12,694 |
| 8415106000 | 601,153 | 393,833 | 65.5% | 348,625 |
| 8415109000 | 110,541 | 67,583 | 61.1% | 57,815 |

The last column applies the [March expansion](cooling.md#when-the-extra-units-arrive) independently to each line. The two other classes together have 64.8% direct Chinese exposure, compared with 8.9% for self-contained equipment. Line 6000 alone accounts for 71% of separate stock required. Chinese units on that line rose by 302,184 even as the wider category shifted away from China.

[Tariff reader](tariff.py) uses [UN Comtrade](https://comtrade.un.org/en/api-docs) monthly tariff lines for January 2024 to October 2026. August–October 2025 reached the preview ceiling. We replaced those three pages with 15 disjoint single-code requests. The 46 usable responses contain 5,013 rows including 2,458 zero quantities. Retain multiplicity even for repeated visible keys. In **all 34 months** sums across the five codes agree with the six-digit counts for world, China and Thailand. This checks aggregation, not equivalence of specifications.

## Could earlier sales explain later arrivals?

Suppose one reported Thai window export sale can cover at most one Thai-origin self-contained US receipt one or two months later. The classifications, timing and survey coverage are assumptions. Allow any destination to compete for that factory sale. A feasible assignment is an upper bound on how much the records **could** have in common. A sale to another market is unavailable.

Across 34 months, exactly one month of transit can match at most 91.13% and exactly two months 90.34%. Allowing either delay can cover all 13,157,488 receipts. Four of six comparisons with the **wrong** seller year also cover every receipt in the January–October windows. The shared seasonal pattern alone is poor evidence of identity.

| Each month's eligible share of Thai window exports | Minimum January–October 2026 receipts unaccounted for |
| --- | ---: |
| 75% | 957,530 |
| 90% | 108,623 |
| 91.9% | 3,925 |
| 92.0% | 0 |

November 2025 through September 2026 offers 5,949,905 sales for 5,308,327 receipts. The ten-month total alone suggests 89.2%. But **March–May receipts of 4,086,489** must draw from January–April sales of 4,442,400. At 91.9% rounded down in each month, those supply only 4,082,564. On a one-per-thousand grid, 92.0% is the smallest uniform cap that allows a complete match. The same test in 2024 required 71.0% and in 2025 69.6%. Allow one to three months and the 2026 threshold drops to 91.2%. Allow zero to three and it drops to 88.7%. None is an estimate of the actual US allocation.

### Checking the bound

[The matcher](shipment_matching.py) spends eligible sales in date order, then independently checks an upper bound. Select months on either side that together touch every permitted sale–receipt pair. Their total capacity bounds every possible match. Equality with a feasible assignment proves optimality. Synthetic tests enumerate covers on 200 small instances. [MatchCover](../../proofs/ResearchLab/Economics/MatchCover.lean) proves that principle and [TwoDates](../../proofs/ResearchLab/Economics/TwoDates.lean) proves the two-month rule.

[Studies.ThaiClock](../../proofs/Studies/ThaiClock.lean) proves `monthly_cap` and `window` on the 2026 counts. `ceiling_at_three_quarters` takes the cover and its cost as hypotheses. [CheckTradeStop](../../proofs/CheckTradeStop.lean) ties the constants to the tables and the [replay](README.md#replay) recomputes the matching and cover. The direct next check is monthly factory sales by destination and model. Even as little as a well-supported cap on US eligibility could exclude the one-to-two-month explanation.
