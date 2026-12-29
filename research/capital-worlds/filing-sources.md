# What the US records reveal

[Results](filing-signals.md) · [Protocol](filing-protocol.md) · [Originals and hashes](filing-inputs.json) · [Searchable annexes](filing-notices.json) · [Aggregate audit](filing-challenges.json)

## Where the Chinese evidence stops

China's [May 2019 announcement](https://m.mof.gov.cn/czxw/201905/t20190513_3256785.htm) and [application rules, pp. 1–3](https://www.gov.cn/xinwen/2019-05/13/5391206/files/eefe071095bc40d0a1a06fffe9bf9657.pdf#page=2) cover applications by companies and associations, substitution difficulties and economic harm. A member applying through an association cannot also apply separately on that application. The rules restrict use of the submitted information to exclusions and specify publication of a list. See the [first decision](https://gss.mof.gov.cn/gzdt/zhengcefabu/201909/t20190911_3384638.htm) and the [second decision](https://www.mof.gov.cn/zhengwuxinxi/zhengcefabu/201912/t20191219_3444518.htm). The [2020 market-oriented purchase process](https://m.mof.gov.cn/zcfb/202002/t20200218_3470901.htm) is a different intervention.

Searches for 对美加征关税 排除 申请 未获 批准, 申报 不通过 税委会 and Chinese retaliation exclusion applications including denials led to application instructions and product decisions. I found no public applicant register with denials and timing. One cannot treat every non-award as a refusal. In particular, no US filing shows when Beijing received credible evidence. The [earlier study](tariff-game-evidence.md) concerns different goods, directions, participants and decisions.

## Unit and calendar

1. Start with the [List 1 action, pp. 5–37](https://ustr.gov/sites/default/files/2018-13248.pdf#page=5) and [List 2 action, pp. 4–16](https://ustr.gov/sites/default/files/enforcement/301Investigations/2018-17709.pdf#page=4). Independently read enumerations and descriptions. Use List 2 Annex C's explicit correction of List 1's truncated chapter 90 reference. The List 1 proposal for the second tranche is outside this construction.
2. Expand the 818 and 279 nonoverlapping subheadings using only the April 2018 Census `CONCORD.TXT` schedule. All 1,097 have suffixes. Include codes with no 2017 consumption imports. The resulting 1,665 and 413 codes form a pre-window product menu. Counts of individual articles, entrants and importing firms remain unknown.
3. Use the original [List 1 status index](https://ustr.gov/sites/default/files/enforcement/301Investigations/12.20.2019_Initial_%2434_Billion_Trade_Action_Index_of_Product_Exclusion_Requests_and_Review_Status.xlsx) and [List 2 status index](https://ustr.gov/sites/default/files/enforcement/301Investigations/07.08.2020_Additional_%2416_Billion_Trade_Action_Index_of_Product_Exclusion_Requests_and_Review_Status.xlsx). In both workbooks rows 5–11 define the process and row 13 defines the columns. Each data row is a unique posted request ID. All recorded decisions are terminal. The submission may have failed on an earlier attempt. Format failures need resubmission and do not supply the missing denominator of attempts.
4. Link by the recorded ten digits. Compare the first posted document per name and code, breaking same-day ties by increasing docket number. Use NFKC, case folding and collapsed whitespace. Trade associations and representatives can file. One name can represent many buyers and related names can represent one. Separate filings for different goods may share a suffix.

| Scope | List 1 | List 2 |
|:--|--:|--:|
| Last index update | Dec 20, 2019 | Jul 8, 2020 |
| Request window | Jul 11–Oct 9, 2018 | Sep 18–Dec 18, 2018 |
| Observed posting range | Jul 16, 2018–Aug 22, 2019 | Sep 24, 2018–Aug 22, 2019 |
| All posted | 10,814 | 2,869 |
| Granted / denied | 3,657 / 7,157 | 1,087 / 1,782 |
| On eligible eight-digit prefix | 10,808 | 2,836 |
| On exact eligible ten digits | 10,715 | 2,772 |
| Granted / denied at ten digits | 3,650 / 7,065 | 1,068 / 1,704 |
| Outside menu, granted / denied | 7 / 92 | 19 / 78 |
| Exact suffix of opposite list | 6 | 20 |
| Matched postings after deadline | 8,004 | 1,563 |
| Matched postings on or after first grant publication | 50 | 4 |
| Distinct normalized matched names | 1,193 | 451 |
| Matched name–code pairs | 2,869 | 737 |
| Repeated pairs / mixed grant and denial | 1,028 / 100 | 261 / 26 |
| Pairs with a first / any grant | 794 / 841 | 220 / 234 |
| Suffixes with any filings / multiple names | 756 / 461 | 187 / 113 |
| Suffixes with a granted first / any granted document | 347 / 357 | 90 / 94 |

An [independent workbook check](filing_integrity.py) reconstructs dates, numeric codes, IDs, names and statuses from the underlying sheet XML and shared strings. It matches all 13,683 records. No formulas or hidden data rows enter. In a [separate schedule check](filing_vintages.py), July and December 2018 concordances reproduce the entire April eligible suffix set for each list. On List 1, 93 unmatched records have a nonexistent suffix under an eligible line and six have valid codes elsewhere, including five grants. On List 2 the counts are 64 and 22, including eight grants among the latter. Eleven more have neither an eligible prefix nor a valid suffix in the schedule. These checks use the recorded numbers without correcting an applicant or inferring an intended code.

The [first procedure](https://ustr.gov/sites/default/files/enforcement/301Investigations/FRN%20exclusion%20process.pdf#page=2) and [second procedure](https://ustr.gov/sites/default/files/enforcement/301Investigations/2018-20246.pdf#page=2) call for specific product detail and consider substitution, harm and strategic importance. The docket allows objections and replies, then merits and customs administration reviews. Posted dates give neither the time of filing nor the decision date. Actual dates of agency access and informal contacts are missing. The List 2 training comparison uses final List 1 statuses that were unavailable during the List 2 filing window. For the [separate early test](filing-signals.md#how-much-transfers), reconstructed dates are taken as reported in the final snapshots.

The [interim tally](https://www.mercatus.org/economic-insights/expert-commentary/investigating-product-exclusion-requests-section-301-tariffs-0) had 2,920 List 2 requests. Its 51-row difference from the final index is unexplained here. Do not append anonymous records. [GAO-21-506, Appendix I, pp. 54–55](https://www.gao.gov/assets/gao-21-506.pdf#page=59) also reports differences between extracted dockets and final indexes and explains difficulty extracting quantities and values from heterogeneous PDFs. The [List 3 page](https://ustr.gov/issue-areas/enforcement/section-301-investigations/section-301-china/200-billion-trade-action) pointed to an online docket. I found no corresponding bulk workbook there. The [GAO account](https://www.gao.gov/products/gao-21-506) cautions against assuming a uniform, fully documented screening rule.

## What can be shared

The [List 1 FAQ, p. 4](https://ustr.gov/sites/default/files/enforcement/301Investigations/Initial%20%2434%20Billion%20%20Trade%20Action%20Exclusion%20Process%20FAQs.pdf#page=4) and [List 2 FAQ, p. 4](https://ustr.gov/sites/default/files/enforcement/301Investigations/Additional%20%2416%20Billion%20Trade%20Action%20Exclusion%20Process%20FAQs.pdf#page=4) allow another request for similar goods and encourage commenting on an existing one. Exclusions can benefit any importer meeting the description. A denied request may concern a different specification, so even a shared suffix and a rival's successful application do not prove relief. The Federal Register language controls.

The [first notice, p. 2](https://ustr.gov/sites/default/files/enforcement/301Investigations/2018-28277.pdf#page=2) alone describes seven entire reporting numbers covering 918 requests plus 24 narrower descriptions. The [first List 2 notice](https://ustr.gov/sites/default/files/enforcement/301Investigations/16_Billion_Exclusions_Granted.pdf) describes 69 exclusions covering 292 requests. Compare the publication **entries**, their statistical numbers and the codes with winners separately.

| By index update | List 1 | List 2 |
|:--|--:|--:|
| Individually parsed entries | 727 | 270 |
| Whole statistical numbers | 17 | 0 |
| Different suffixes mentioned as covered | 365 | 99 |
| In the pre-window menu | 355 | 95 |
| Also having a granted document | 355 | 92 |
| Matched granted documents lacking a literal published match | 6 | 7 |
| Name–code pairs with no own grant | 2,028 | 503 |
| Of those, with another winning name | 1,214 | 335 |
| Also having a literal published match | 1,200 | 323 |

The [audit](filing_publication.py) checks consecutive labels, multiple reporting numbers, a negative exception and three internal spaces in PDF text. Four image annexes use searchable public-inspection versions matched by Federal Register document ID and counts, checked separately for [September List 1](https://public-inspection.federalregister.gov/2019-20441.pdf), [October List 1](https://public-inspection.federalregister.gov/2019-21420.pdf), [September List 2](https://public-inspection.federalregister.gov/2019-20440.pdf) and [October List 2](https://public-inspection.federalregister.gov/2019-21419.pdf). The two October code sequences agree with the USTR searchable copies. We separate initial entries from rewriting instructions and later grants. Some texts identify both older and newer statistical numbers. This literal scope check leaves subsequent amendments and expirations unresolved.

The [February 2020 notice](https://ustr.gov/sites/default/files/enforcement/301Investigations/%2434_Billion_Notice_of_Product_Exclusions_and_Amendments_February_2020.pdf) adds four entries after the first snapshot. The [July 16, 2020 publication](https://ustr.gov/sites/default/files/enforcement/301Investigations/%2416_Billion_Exclusion_Granted_July_10_2020.pdf#page=2) after the second snapshot explicitly republishes an exclusion under another note. Its suffix matches the last of the four February additions. The [agency web page](https://ustr.gov/issue-areas/enforcement/section-301-investigations/section-301-china/16-billion-trade-action) labels that link July 10. Counting publication events as independent successful requests would double count this example. The study measures neither duty refunds nor utilization.

## Market controls and prior work

The [Census import layouts](https://www.census.gov/foreign-trade/reference/products/layouts/imdb.html) and the layouts inside each [historical archive](../reallocation/files.json) distinguish customs districts from countries and general imports from imports for consumption. The [existing reader](../reallocation/trade_tape.py) reconciles four quantity and value columns against commodity totals for 2,127,267 detail rows in December 2016 and 2,180,760 in December 2017. The [study reader](filing_inputs.py) separately reconciles all 84,965,916 Census cards in 2017 before selecting China. Card count is an activity measure. No importer identifiers are present. The annual 2017 China values on these suffixes are $31.83 billion and $13.84 billion. Those values differ from the dollar amounts in the two actions’ names.

Only the [later activity challenge](filing-signals.md#giving-both-sides-the-newer-activity-measures) uses January–April 2018 economics. The April year-to-date tape has 1,272,894 detail rows and 28,345,229 cards across origins. The reader reconciles 68,736 commodity-level cells. These are pre-application months that can include anticipation of changes in tariffs. July and December contribute schedule checks only.

On December 29, 2026 the local `lab-papers` search used abstract scope, all years, limit eight, no full-text availability filter. The snapshots were PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. The queries `tariff exclusion*`, `"Section 301" tariff`, `tariff exemption* China`, `tariff lobbying exclusion*` and `tariff filing trade` returned zero. These shelves miss much of trade economics.

The [Federal Reserve account, figure 3](https://www.federalreserve.gov/econres/notes/feds-notes/factors-affecting-recent-us-tariffs-on-imports-from-china-20210217.html) and [PIIE's early product comparison](https://www.piie.com/blogs/trade-and-investment-policy-watch/2019/ustr-tariff-exclusion-process-five-things-know-about) were visible before the study. [Chor, Grant and Li, May 2025, pp. 1, 17](https://cowles.yale.edu/sites/default/files/2025-06/CGL_May2025.pdf) also connect information transmission to exclusions, with applicant and lobbying information. These overlap the same US policy records. Our comparison concerns selection, the fresh answer tests and prediction under a different model. The underlying episode overlaps. We estimate no lobbying effect.
