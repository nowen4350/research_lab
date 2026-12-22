# Does a better probability forecast buy better leads?

**Keep the industry ranking.** The [shared adjustment](transfer.md) improved average probability error in all four periods. With ten places on a research list, it shifted 782 of 9,100 slots and gained an estimated 11.08 confirmed crossings. The gain reversed in 2014 and remained uncertain in the pooled sample.

[Protocol](leads-protocol.md) · [Rankings frozen before grading](https://github.com/nowen4350/research_lab/commit/9b244ff) · [Scorer](product_leads.py) · [Results](leads.json)

We used the same Atlas panel, with 910 country-year lists in 231 countries and territories. Each model learned from earlier outcomes in other countries. Each product starts below a revealed comparative advantage of one. A hit means it reached one or more five years later. The budget is illustrative. Reaching the threshold cannot tell us whether a country could supply a specific buyer.

| Ranking | Confirmed hits per 100 | Also ≥$1M exports | Slots with unknown outcome |
|---|---:|---:|---:|
| Uniform | 4.62 | 2.55 | 778.5 |
| Industry | 26.47 | 18.21 | 522.7 |
| Within-industry distance split | 26.39 | 18.14 | 545.1 |
| Shared distance adjustment | 26.59 | 18.38 | 559.5 |

Every queue took ten slots, including products with missing outcomes. Uniform tie-breaking at the cutoff gives fractional expected counts. Moved slots sum positive changes in selection probabilities, the minimum turnover compatible with those probabilities. The dollar check uses the same lists. All models scored historical data we had previously analyzed, so this remains exploratory.

### Where the decision fails

Per 100 slots the shared advantage was +0.305, +0.162, −0.355 and +0.380 in the four successive cohorts. Three different checks rule out switching under the protocol.

- One baseline year favored industry.
- Keeping rankings fixed and resampling countries 5,000 times gave a central 95% range of −0.225 to +0.458 for confirmed hits. Requiring $1 million gave −0.116 to +0.457.
- Counting unknowns as zero gives +0.122. Completing each missing outcome the same way in both lists yields sharp limits of −0.297 to +0.945. Unknowns in slots both rules selected with equal probability cannot change the difference.

The much larger gap between uniform and industry survives even the least favorable missing labels. A next test could isolate how much of this comes from simply selecting products closest to one at baseline. There is no intervention here and no estimate of what a human would uncover by reading a lead.

## Replay

Use the cached [Atlas core release](../../data/collections/atlas-v1.json) from the repository root. The first line checks the digest before scoring. The second reproduces the lock alone.

```sh
python research/export-entry/product_leads.py | diff - research/export-entry/leads.json
python research/export-entry/product_leads.py --freeze | diff - research/export-entry/leads-lock.json
python -m pytest -q research/export-entry/test_product_leads.py
```

In the JSON each per-100 vector reports confirmed hits, confirmed hits above the dollar floor, gain against industry and its lower and upper missing-label bounds. The two interval vectors give the 2.5th, 50th and 97.5th percentiles for the main and dollar outcomes.
