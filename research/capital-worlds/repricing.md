# What disappears when software costs almost nothing?

US investment and existing wealth · 27 December 2026 · [China and US flows](investment.md) · [When would a buyer wait?](reset.md)

**American investment spending is much more exposed than the measured stock of capital.** Cut every software acquisition and replacement price by 99.9% at unchanged quantities. In the 2025 US private nonresidential accounts, the static revaluation removes **3.37% of net stock**, **17.47% of gross investment spending** and **12.56% of net investment**. Existing software can still perform exactly the same work. A cheaper way to make new software need never change the price of the old service.

These are three measurements of one scenario. Adding them would count some capital more than once. A factory that already owns its control program has lost little if nobody could buy or sell it separately. If competitors can copy the entire production method, losses to the factory's future profits could exceed the book of software many times over. Evidence on the second channel needs operating margins, exclusion, displacement and ownership. See [software payments](payments.md), [Adobe](../productive-capacity/adobe.md) and [industrial upgrading](README.md).

## Three different accounts

The [BEA industry workbooks](https://apps.bea.gov/national/FA2004/Details/Index.htm) measure assets used in production. Each worksheet supplies industry, asset, dates, units and vintage. Align the six Datasets sheets by industry and asset at each date, retain zeroes and add the three software rows. The private nonresidential denominator is equipment plus structures plus all intellectual property products. The 30 September 2026 files use millions of dollars. The table divides sums by 1,000.

| US private nonresidential, 2025 | Software, $bn | All, $bn | Amount removed, $bn | Percent removed |
|---|---:|---:|---:|---:|
| Net stock at year end | 1,287.010 | 38,200.461 | 1,285.723 | 3.366 |
| Gross purchases and own production | 751.349 | 4,296.704 | 750.598 | 17.469 |
| Depreciation | 637.105 | 3,388.361 | 636.468 | 18.784 |
| Annual investment less depreciation | 114.244 | 908.343 | 114.130 | 12.565 |

The last two rows are a separate price convention. Apply the same lower price to the entire year's investment and depreciation. An unexpected overnight fall at year end leaves the two earlier annual flows alone. A partial change affecting prepackaged software alone removes **1.19%** of the aggregate net stock, against **0.58%** for own-account alone. An unchanged licence price with cheaper production removes **zero** of the billed amount on those licences. The [calculator](reset.py) reports four price levels in [reset.json](reset.json). No tax or company valuation is inferred.

An original program, its customer copies, freely available copies and hosted service are different objects. Under [BEA chapter 6, PDF pp. 40–41](https://bea.gov/resources/methodologies/nipa-handbook/pdf/chapter-06.pdf#page=40), own-account software uses estimated production cost. Originals for commercial copying or incorporation into products can enter R&D. Holding that category fixed is consequential. Covering the cost of all instructions by driving down only the wage bill for producing code would require additional evidence. The [BEA rate schedule, PDF p. 11](https://apps.bea.gov/national/pdf/BEA_depreciation_rates.pdf#page=11) lists annual rates of 55% for prepackaged software and 33% for custom and own-account. Rapid turnover helps account for the relative size of the flow.

## The stock identity needs another term

The [valuation definitions](https://www.bea.gov/resources/learning-center/definitions-and-introduction-fixed-assets) use end-of-year prices for the net stock and average-year prices for depreciation. Write the residual as closing stock less opening stock less investment plus depreciation.

| Same aggregate | End 2024 | Investment | Depreciation | End 2025 | Residual |
|---|---:|---:|---:|---:|---:|
| Current measures, $m | 1,205,413 | 751,349 | 637,105 | 1,287,010 | −32,647 |
| Fixed 2017 prices, $m | 1,338,831 | 857,491 | 726,858 | 1,469,462 | −2 |

The residual in current dollars is negative in 36 of 45 adjacent comparisons from 1980 through 2025. The ratio of current to fixed-price software investment declined by 14.79% between 2015 and 2025 in these files. Neither fact identifies a causal AI effect. In fixed prices, discrepancies larger than $60 million remain in 2001, 2004, 2005 and 2008. [BEA records qualifying disaster losses](https://bea.gov/help/faq/1014) separately. We lack attribution of these residuals. The fixed-price detail here checks the same asset over time. BEA cautions against using it to calculate shares.

A price fall on surviving assets can reduce measured net worth at the same instant that a potential entrant gets richer in production possibilities. [NIPA treatment of holding gains, PDF p. 25](https://www.bea.gov/resources/methodologies/nipa-handbook/pdf/chapters-01-04.pdf#page=25) separates asset price changes from current production. A lower investment bill on one side of the accounts leaves open what happens to imports, the income formerly spent on that production and the output the displaced resources now make.

## Who holds the stock

**Three of five calls in the [frozen plan](repricing-plan.md) passed.** The [lock](repricing-lock.json) in `c162e3c` seals the 222 ordered 2015 inputs before scoring against 2025, digest `c18f430a…`. Earlier and later data live in one revised vintage. The analyst had seen some rows and the national investment totals. Treat these as retrospective comparisons with the stated prior knowledge. All percentages use the current measure at the target date.

| Call for 2025 at a budget of eight industries | Observed | Pass |
|---|---|---|
| Over 60% of software stock outside publishing, system design and information and data processing | $926.270bn, 71.97% | Yes |
| Largest software holders in 2015 cover half the 2025 software stock | 55.61% | Yes |
| Those holders cover more 2025 software investment than the largest 2015 software investors | 54.09% versus 56.18% | No |
| Computer stock beats software stock for coverage of computer purchases | 59.27% versus 56.85% | Yes |
| Half the software made for internal use lies outside the old software leaders | 27.77% outside by investment | No |

The two software lists overlap on seven slots. Changing the budget to three or five misses half the stock. With eight slots, the hardware comparison passes for 28 of 36 rolling ten-year pairs, the stock-over-software-spending comparison for five. They overlap in time. Removing the largest 2025 software holder, information and data processing services (5140), then rebuilding the lists **reverses both winners**. Eight of the 74 single omissions reverse each comparison. That industry alone represents $33.116bn of $99.894bn in own-account investment.

Finance and insurance (eight industries) holds $287.735bn of software net stock. Manufacturing (21 industries) holds $70.371bn. These measures do not locate ultimate shareholders or test whether taking the asset away stops production. Industry cells may be based on judgment or extrapolation. The national cross-check is the [BEA investment table, lines 1–5](https://fred.stlouisfed.org/release/tables?eid=1231282&rid=53) and [investment bridge, p. 3](https://apps.bea.gov/national/FA2004/IPP_totals.pdf#page=3). The three rounded industry sums for purchases and own production differ from the detailed national lines by $5m, $4m and $4m. All fit a $0.5m per cell rounding allowance. That reconciliation cannot verify industry placement.

## Checks

Run `just verify-repricing` to test the [aggregate history](capital-series.json), [five calls](repricing.json), [flow intervals](investment.json), [timing decisions](reset.json) and 13 tests. `just verify-repricing-data .local` also rebuilds the six panels, 285,936 cells from 74 industries, 14 asset groups and 46 years, and checks 43 inputs and 108 passages from [the ledger](repricing-evidence.json). Store files by ledger name under `.local/repricing/work`. To reconstruct the lock separately use `PYTHONPATH=. uv run --locked --offline python research/capital-worlds/fixed_accounts.py .local`. The [scorer](repricing.py) compares the lock before any re-ranking. For the source rebuild use the hashes, because live tables revise prior years.

`just verify-proofs` includes [the reader](../../proofs/CheckRepricing.lean) for 15 rows across three files. [Studies.Repricing](../../proofs/Studies/Repricing.lean) proves `reconciliation` in millions and `revaluation` for every common positive price decline holding quantities fixed. The [history tests](test_repricing.py) also check category sums, rankings, year identities and domain failures. Lean checks consequences of the supplied numbers. It cannot certify an industry estimate or a firm's ability to switch.

The [ledger](repricing-evidence.json) includes the local PubMed and arXiv snapshots, all 29 abstract queries across these three notes and their result counts. Most return no match. Fiscal tables and company disclosures required direct searches. The inference-market preprint in the search results measures a different object. We did not use its turnover rates to value the capital stock.

**What could overturn the economic reading?** Follow existing installations through competitive renewal with a verified price of fully replacing each system, including embedded code and the residual data and execution bills. Measure accepted output on the same line. Older customer copies that keep their price despite collapsing creation cost break the common price assumption. A loss of demand for the service can also impair assets with no decline in replacement cost.

[Release repricing-v1](../../releases/repricing-v1.json) pins the tested code, aggregate comparisons, 43 archived inputs and four replays. With the [restored archive](../../releases/), run `just replay repricing-v1 repricing`, `just replay repricing-v1 repricing-data`, `just replay repricing-v1 knowledge` and `just replay repricing-v1 cached-repricing proofs/.lake/packages`.
