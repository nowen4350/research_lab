# Did the third choice improve across consumer goods?

[Protocol](consumer.md) · [History and oracle limits](lookback.md)
# Results

**The three-year ranking passed the transfer check.** We [sealed the lists](https://github.com/nowen4350/research_lab/commit/19de749) across 21,435 markets before scoring. One lacked a following year. Of the 2,090 declines across 147 buyers, 67 had total import value at least as high the following year. The buyer is an importing economy. All trade values are nominal.

| Third slot only | Events | Latest year | Three years | Change, percentage points |
| --- | ---: | ---: | ---: | ---: |
| All declines | 2,090 | 7.74% | 9.22% | +1.48 |
| Different choices | 975 | 6.50% | 9.67% | +3.17 |
| Historical choice dormant in latest year | 159 | 6.59% | 8.09% | +1.50 |

The 95% range across paired importer resamples was +0.75 to +2.18 percentage points. Removing any year gave +1.26 to +1.71 points. Removing any heading gave +1.28 to +1.75. Multiple years reuse sales observations as both outcomes and subsequent predictors. The bootstrap keeps those buyer histories together but does not account for common product or year shocks. There is no universal claim about all products.

[Full output](consumer-results.json) records each row as count, current mean, historical mean and difference, in fractions. Use `python research/export-entry/consumer.py --score | diff - research/export-entry/consumer-results.json` with the [bilateral archive](partners.md#replay) and `python -m pytest -q research/export-entry/test_consumer.py`. The score checks [the ranking lock](consumer-lock.json) before joining later sales. The initial SQL reads 2013–23 for rolling features, with the last year's outcome added only after verification.
