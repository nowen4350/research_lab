# What recipient names miss

**Three awards pair Lexmark with a printer, copier or multifunction device term.** Each has a different recipient ID. The brand is absent from every eligible recipient and parent name on all three awards. Two were in the first half of FY2025 and one was in the first half of FY2026. Lenovo had no hits in these windows. The joint [prediction](brand-protocol.md) passed, with Lexmark alone clearing the threshold in both periods. A mention cannot confirm what was delivered or who made the components.

**The brand persisted across a change of owner.** [Xerox reported closing the Lexmark acquisition](https://www.sec.gov/Archives/edgar/data/1770450/000119312525155007/d91487d8k.htm) on July 1, 2025, between the two windows. The last mention falls after the sale. Carrying the [previous investor relationship](distribution.md#date-the-relationship) forward on the strength of a product name would misdate it. Conversely, Lenovo appears as a [direct recipient in the full FY2025 archive](procurement.md#breadth-in-the-reported-network). A zero here applies only to this snapshot, window and selection rule.

## Follow the wording through the filters

Each pair shows **FY2025 / FY2026**, October through March in both fiscal years. Count distinct awards except in the last column, which counts distinct recipient IDs. These are Defense-awarded contracts with a positive obligation in the selected product or service codes. Counts can overlap across brands and years.

| Brand | In recipient or parent name | In description | With nearby product word | After exclusions | Additional awards | Additional recipient IDs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Lenovo | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Lexmark | 0 / 0 | 4 / 3 | 2 / 1 | 2 / 1 | **2 / 1** | 2 / 1 |
| Dell | 384 / 275 | 270 / 152 | 123 / 80 | 84 / 55 | **56 / 44** | 25 / 26 |
| Canon | 0 / 1 | 1 / 0 | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Epson | 0 / 0 | 3 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 |

Dell provided the positive control in both periods. Of 84 and 55 qualifying Dell awards, 28 and 11 already had Dell in a name field. Eleven recipient IDs appear in both lists of additional Dell hits. No award key recurs across periods for the same additional brand. Both invented brands returned zero. Only one additional Lexmark award in the second period keeps the prediction above its threshold. Losing it on review would undo the result.

The [same August 6, 2026 snapshot](vintages.py) supplied both files. Starting with 4,489,792 and 2,529,673 annual actions, the [date, code and positive obligation filters](brand-scope.sql) retained 35,654 and 30,704 actions. All had nonblank descriptions, distinct transaction keys and an award with a single recipient ID in the expected format. This yielded **35,296 and 30,397 awards** across 2,868 and 2,708 recipient IDs. A separate Arrow CSV read and Python grouping reproduced the populations, brand counts and component counts.

## How much do the component descriptions tell us?

None of **2,206 and 2,048** award observations for codes 5961, 5962 and 5998 mentioned a standalone term from the [14 selected chip makers and marks](brand_rules.py). We used only actions in those codes for this check. Even a nonempty description may give very little information. The dictionary omits many makers, spellings and model numbers. No estimate of the origin of those components follows from zero hits.

**How often is the same wording reused?** After scoring we added a [separate check](description-coverage.sql). Compare descriptions within a fiscal window and product code after normalizing whitespace and case. For each award and group of codes, call the wording shared if every description appears under at least two recipient IDs, including the current one. Repeated modifications by a single recipient cannot cause that outcome. The two groups can overlap if one award has several codes.

| Award observations | FY2025 | FY2026 |
| --- | ---: | ---: |
| Component awards with all wording shared across at least two IDs | 241 / 2,206 | 265 / 2,048 |
| Component awards with all wording shared across at least five IDs | 196 / 2,206 | 228 / 2,048 |
| Component awards with only the exact product code label | 6 / 2,206 | 0 / 2,048 |
| Component awards with any mixed letter and digit token | 40 / 2,206 | 34 / 2,048 |
| Other awards with all wording shared across at least two IDs | 1,118 / 33,090 | 490 / 28,349 |

Repetition alone is an incomplete explanation for the lack of named makers. Two recipients can sell the same product, and minor variations make generic wording look unique. The [74 observations](description-results.json) with a continuous word of five or more ASCII letters and digits including at least one of each could include dates, administrative references or product models. The test misses shorter and punctuated numbers. It cannot identify a maker.

**Next test.** Select a sample of descriptions with and without mixed tokens. Have two readers independently compare them with dated invoices or public purchase records, masking the proposed brand and country. Match the legal entity, award and product. Score how many makers are confirmed per record reviewed against a recipient-name search. Count inconclusive cases separately. Record the seller, manufacturer, component origin and ownership date as separate claims.

## What the comparison measures

The [2019 Inspector General summary](https://www.dodig.mil/reports.html/Article/1920236/audit-of-the-dods-management-of-the-cybersecurity-risks-for-government-purchase/) names Lenovo computers and Lexmark printers in its review of FY2018 purchase cards. That finding supplied the search terms. These later files cover prime contract actions, a different reporting channel. No card transaction was matched to a later contract. [What that audit can establish](procurement.md#what-an-audit-can-establish) explains the distinction.

We committed the [protocol](brand-protocol.md), [search code](brand_read.py) and [prediction digest](brand-lock.json) in [61e3b6f](https://github.com/nowen4350/research_lab/commit/61e3b6f) before searching descriptions. This tests a retrieval rule in previously used files. It cannot estimate prevalence among purchases. The prediction required the same target to add at least one award in each period. A comparison brand had to add at least one per period and both invented brands had to return zero.

An additional award requires at least one named recipient and a qualifying description among its eligible actions. None of the recipient or parent labels on those actions can contain the brand. Use both raw and standardized names. Count a repeat award once per brand per window. A match still permits an alias, an unrecognized alternative, an excluded item described in unexpected wording or an order later cancelled. A miss can reflect a catalog number, abbreviation, a different code or the broad exclusions. Later deobligations do not reverse a hit in this search. A literal mention earns no buyer-to-manufacturer link in the [graph](README.md#follow-a-link).

## Replay

Run `just verify-brand-mentions .local` and `just verify-description-coverage .local` against the [two pinned Treasury ZIPs](brand-lock.json) under `industry/august/`. Use the original `FY2025_097_Contracts_Full_20260806.zip` and `FY2026_097_Contracts_Full_20260806.zip`. The [shared loader](treasury_inputs.py) checks the number of rows after agency and fiscal-year filters. Allow at least 2.2 GB for one temporary member and 8 GiB for DuckDB. On Linux the CSV member uses `/dev/shm`. No persistent database is built.

With only Git inputs, run `just verify-brand-rules`. It exercises repeat awards, false matches, control failures and a two-member miniature archive. The [aggregate file](brand-results.json) retains the intermediate counts. No descriptions, individual IDs or names of resellers are exported.
