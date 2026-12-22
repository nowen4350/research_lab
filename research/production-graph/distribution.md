# A US distributor across two acquisitions

**Ingram Micro appears under 14 distinct prime recipients in five fiscal years between its 2016 acquisition and 2021 sale.** Five primes recur across years. Nine of the 14 had reported the same distributor before the acquisition. One accounts for 78.1% of the filed amounts in the interval. The evidence supports a recurring **historical distribution relationship**. The reports do not establish dependence on a particular manufacturer, component or country of production.

This is an exploratory follow-up to the [country screen](procurement.md#breadth-in-the-reported-network). We looked for familiar company names, inspected their counts and selected two US legal entities with documented changes of ownership. We did not sample all mergers. Both firms also had an identically named second registration in the federal data. Neither second registration enters these totals.

## Date the relationship

**Ingram Micro Inc.** The [December 5, 2016 merger filing](https://www.sec.gov/Archives/edgar/data/1018003/000095010316018483/dp70893_8k.htm) identifies the surviving US company as an indirectly controlled subsidiary of Tianjin Tianhai, organized under PRC law. Ingram had [announced federal investment clearance](https://www.sec.gov/Archives/edgar/data/1018003/000095010316017536/dp69930_ex9901.htm). The [issuer's 2018 filing, p. 1](https://static.cninfo.com.cn/finalpage/2018-09-20/1205456148.PDF#page=1) identifies Tianjin Tianhai as the former name of HNA Technology. [Ingram's 10-K, under 2029 Notes](https://www.sec.gov/Archives/edgar/data/1897762/000162828025010298/ingm-20241228.htm) dates the Platinum acquisition to July 2, 2021. The [buyer's July 7 announcement](https://www.platinumequity.com/news/platinum-equity-completes-acquisition-of-ingram-micro-for-7-2-billion/) identifies HNA Technology as seller. We used closing dates.

**Lexmark International, Inc.** The [November 29, 2016 filing, item 2.01](https://www.sec.gov/Archives/edgar/data/1001288/000119312516779017/d300421d8k.htm) describes a separate holding-company structure. [Lexmark's account of the deal](https://www.lexmark.com/en_us/about-us/company-overview/lexmark-governance.html) identifies a Ninestar-led consortium and describes an independent US board and restrictions on investors' operational control and access under a national security agreement. These are the company's representations. [Xerox's filing](https://www.sec.gov/Archives/edgar/data/1770450/000119312525155007/d91487d8k.htm) records acquisition from Ninestar Group on July 1, 2025 and identifies the operating company under the acquired holding entity. Keep this investor relationship distinct from Ingram's control relationship.

The [reviewed periods](periods.json) are open at both ends. Both closing days stay outside the comparison because intraday timing is unknown. No retained report fell on a boundary. Periods describe ownership between documented events. The action date need not be the date of performance or delivery. We make no inference about who has operational access from an equity stake.

## Count relationships once

| Measure between closings | Ingram Micro | Lexmark |
| --- | ---: | ---: |
| Reports selected by legal name and US country | 134 | 12 |
| Reports retained by the identifier rule | 133 | 9 |
| Of those, exact corporate profile on that report | 133 | 7 |
| Distinct prime UEIs / reported prime parent UEIs | 14 / 10 | 2 / 2 |
| Prime UEIs in at least two fiscal years | 5 | 2 |
| Distinct prime awards / active fiscal years | 80 / 5 | 7 / 6 |
| Distinct prime, award and subaward number combinations | 88 | 9 |
| Sum of positive reported amounts | $30,471,581.67 | $813,307.85 |
| After omitting the largest prime by reported amount | $6,674,594.02 | $352,688.00 |

All retained in-period amounts were positive. All have different report IDs, Defense awarding and funding codes and complete combination keys. Seven of Ingram's 88 combinations repeat, one 38 times. Three have different amounts across reports. Counting just the smallest or largest amount once per combination gives $28.76 million or $28.87 million. These are sensitivity checks. The filings alone do not tell us which amounts replace earlier values, so none of these sums is verified expenditure. The descriptions of 48 Ingram reports from four primes include a broad term such as computer or network. That filter cannot identify a chip.

**Parent labels can point to the future.** Of the 133, 111 now list a parent beginning with Platinum Equity. The other 22 name Ingram itself. None begins with HNA. Only one of the nine Lexmark reports has a parent label beginning with Ninestar. These are the labels in this download, and the data cannot tell us who changed them when. A name-only method can both merge registrations and miss historical owners.

Of Ingram's 14 prime IDs, nine also appear before and three after the period. One appears on both sides. All three windows have different lengths. Selection, reporting rules, industry mix and reporting coverage vary over time. This is evidence for pre-existing links, with no estimate of the acquisition's causal effect.

## How unusual is that breadth?

For each period, compare other US-coded subrecipient UEIs with valid prime and recipient IDs in the same extract and on the same dates. The narrower comparison requires the same **number** of active fiscal years and from 80% to 125% as many reports. These exploratory thresholds were chosen after seeing the examples. Each peer counts once.

- **Ingram.** 639 of 36,051 other IDs (1.8%) reached at least 14 primes. Among 498 with similar reporting volume and years, 128 did (25.7%) and 255 reached at least five recurring primes (51.2%). Of those 498, 281 had a description containing hardware, computer, monitor or network. Among these 281, 106 reached 14 primes. The terms are broad and can include services.
- **Lexmark.** 325 of 381 comparable IDs reached two primes. Two buyers in this interval is common.

This [comparison](peer-counts.sql) adjusts for opportunities to observe a link. It does not match on a distributor's business model. A UEI may identify only part of a business. Sparse descriptions and changing parent IDs limit interpretation. No recipient rankings or individual transactions are published.

## Check the corporate identity

1. Search the [16 yearly exports](years.json) for a US country code and exact legal name after normalizing Unicode, case and punctuation. Preserve corporate suffixes. This yields 463 Ingram and 18 Lexmark reports across all periods, each name with two distinct UEIs.
2. Independently transcribe the opening SEC filing's legal name and headquarters profile. Combine name, first address line including suite, state abbreviation and five-digit ZIP with `|`. Use [the same normalization](owner-periods.sql), expanding neither abbreviations nor missing suites. Drive, Suite, West and Road map to DR, STE, W and RD. Compare SHA-256 of the UTF-8 string with the [reviewed digests](periods.json). There are 224 and 11 exact profile matches respectively. This is a reproducibility check, not a secrecy guarantee.
3. Accept one unambiguous pair of a 12-character UEI and nine-digit DUNS at that profile. Require the two IDs to map one-to-one within the same-name candidates. Hold both fixed over other dates, retaining 461 and 14 rows respectively. Count the same-profile subset separately. Shared registration data make the IDs correlated. This is a retrospective linkage using today's identifiers.
4. Compare subaward action dates to the two independently sourced closing dates. The test suite covers same-name different suites, contradictory IDs, ownership boundaries, missing periods and repeat reports. Name, parent string, proximity or DUNS alone cannot pass.

**Next check.** Choose ownership changes independently of award frequency, mask parent labels, verify dated ownership with two readers, then compare recovered reporting breadth with a present-day name join. A second test needs product-level invoices, audited resale records or independent procurement records to distinguish distribution from production.

[Results under `owner_windows`](purchasing-results.json) · [Code](owner_periods.py) · [Replay](README.md#replay)
