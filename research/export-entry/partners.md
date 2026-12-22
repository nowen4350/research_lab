# Where did import spending rise when the top partner fell?

**Start with existing links.** When the leading partner's sales to a market halved, the next three direct partners captured 35.57% of the other partners' gains on average. Replacing the third name with one chosen through related products lowered that to 33.78%. This is a comparison of ways to spend three research slots. We did not observe sourcing decisions.

[Rules before scoring](routes.md) · [23,948 shortlists sealed before scoring](https://github.com/nowen4350/research_lab/commit/25f762b) · [Results](route-results.json)

Across the nine medical headings we screened 23,948 importer, six-digit item and year combinations. One had no next-year observations. In 2,964 the leading partner fell by at least half. Nine of these had no gains elsewhere and count as zero coverage. Only 339 had total nominal imports at least as high in the next year.

| Three names chosen in advance | Mean fraction of gains captured | Events with a pick gaining at least 25% of the loss |
| --- | ---: | ---: |
| Next direct partners | 35.57% | 759 / 2,964 |
| Biggest exporters to other markets | 29.89% | 599 / 2,964 |
| Two direct, then one via related products | 33.78% | 736 / 2,964 |

Partners with any positive baseline sales accounted for 93.51% of aggregate positive dollar increases outside the lead partner. Their mean share across events was 87.70%. The difference shows how much the largest markets affect a dollar-weighted result.

**Checks.** Restricting to 2,734 events with the same leader still recorded gave 35.30% direct versus 33.51% with the related-product choice. Removing one baseline year at a time put the difference between −1.96 and −1.52 percentage points. Removing one heading at a time put it between −2.35 and −0.84 points. The second metric also favored direct links in every omission. These are sensitivity checks on overlapping markets. They give no independent sampling interval.

**Limits.** Values can fall because of price, changes in demand, reporting or one-off purchases. Conditioning on a large fall favors reversals. A partner can resell goods from another origin. Annual data cannot show whether a buyer changed suppliers or received enough physical stock. New routes and existing routes may have different reporting thresholds. A worthwhile next comparison would select the third slot using several years of purchases and measure the remaining benefit of knowing which partner will gain in advance.

## Replay

Use the [cached bilateral release](../../data/collections/atlas-bilateral-v1.json) with the locked environment. The command reproduces the digests before joining future outcomes. The unscored version emits the [lock](route-lock.json). Individual rankings stay private.

```sh
python research/export-entry/routes.py --score | diff - research/export-entry/route-results.json
python -m pytest -q research/export-entry/test_routes.py
```
