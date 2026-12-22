# Does trade history transfer to consumer goods?

[The medical comparison](lookback.md) suggested one simple change. Keep the two biggest direct alternatives and choose the third by total purchases over the current and preceding two years. This separate product test freezes that rule against a current-only list. It uses the same Atlas vintage, years and many of the same countries. It is a product transfer test and cannot demonstrate future performance or independent economies.

Before opening outcomes, take the nine HS92 headings 4202 (bags and similar containers), 6109 (T-shirts and similar garments), 6110 (sweaters and similar knitwear), 6203 and 6204 (selected garments), 6403 and 6404 (footwear), 6911 (porcelain household articles) and 9403 (other furniture). Use every six-digit item in these groups, across all countries. Freeze only lists for 2015–2023. The [market eligibility, top partner loss and gain definition](routes.md) stay unchanged. Rankings use only flows recorded by each baseline year, ties go to lower numeric partner IDs, and an empty slot earns zero. Commit the lists by digest before the evaluator reads next-year values. Label overlap across adjacent years explicitly.

**Test.** Compare the per-event share of positive gains from the third slot using three-year spending versus the most recent year. Require an improvement across events, after omitting any one heading, after omitting any one baseline year, and a positive 2.5th percentile under 5,000 paired resamples by importer. Aggregate within importer before sampling and divide by the sampled event count. Report changes separately for cases where the lists differ and the historical choice had zero sales in the latest year. Report the recovery and missing counts. If the effect fails, retain the current-only rule for untested categories. Prices, availability, production and actual replacement remain unobserved.

## Results

**The three-year ranking passed the transfer check.** We [sealed the lists](https://github.com/nowen4350/research_lab/commit/19de749) across 21,435 markets before scoring. One lacked a following year. Of the 2,090 declines across 147 buyers, 67 had total import value at least as high the following year. The buyer is an importing economy. All trade values are nominal.

| Third slot only | Events | Latest year | Three years | Change, percentage points |
| --- | ---: | ---: | ---: | ---: |
| All declines | 2,090 | 7.74% | 9.22% | +1.48 |
| Different choices | 975 | 6.50% | 9.67% | +3.17 |
| Historical choice dormant in latest year | 159 | 6.59% | 8.09% | +1.50 |

The 95% range across paired importer resamples was +0.75 to +2.18 percentage points. Removing any year gave +1.26 to +1.71 points. Removing any heading gave +1.28 to +1.75. Multiple years reuse sales observations as both outcomes and subsequent predictors. The bootstrap keeps those buyer histories together but does not account for common product or year shocks. There is no universal claim about all products.

[Full output](consumer-results.json) records each row as count, current mean, historical mean and difference, in fractions. Use `python research/export-entry/consumer.py --score | diff - research/export-entry/consumer-results.json` with the [bilateral archive](partners.md#replay) and `python -m pytest -q research/export-entry/test_consumer.py`. The score checks [the ranking lock](consumer-lock.json) before joining later sales. The initial SQL reads 2013–23 for rolling features, with the last year's outcome added only after verification.
