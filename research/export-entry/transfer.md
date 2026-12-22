# What transfers across industries?

**Share the distance adjustment for the next replication.** When we left each country’s history out, a small adjustment shared across industries improved on the industry model in all four cohorts. Splitting each industry separately by distance did worse in every cohort. The shared gain was only about 0.11% of baseline loss. The [ten-slot follow-up](leads.md) found too little evidence to change which products to investigate.

[Exploratory protocol](transfer-protocol.md) · [Code](transfer_distance.py) · [Results](transfer.json) · [Earlier comparison](forecast.md)

The target is reaching a revealed comparative advantage of at least one five years later, starting below one. A higher value of this indicator means a larger share of a country's exports than that product's share in world exports. The forecast uses the [Atlas measure](https://atlas.hks.harvard.edu/glossary/) of how far the product lies from the country's existing capabilities. Distance here is unrelated to shipping miles.

We used the same historical cohorts after seeing the earlier scores. For each test country we subtracted its earlier counts at **every** level. The model retains the country’s baseline characteristics, and published world aggregates can include that country. The shared model takes the industry probability and adds half the change that distance makes in a model without industry, clipping at zero and one. This lets a small industry use information from other industries. The previous split estimates separate changes for each industry.

| Baseline | Industry Brier × 1,000 | Gain from splitting | Gain from sharing |
|---|---:|---:|---:|
| 2004 | 50.343 | −0.037 | +0.118 |
| 2009 | 41.436 | −0.120 | +0.017 |
| 2014 | 37.371 | −0.093 | +0.008 |
| 2019 | 35.425 | −0.098 | +0.045 |
| All 747,047 complete | 41.041 | −0.087 | +0.046 |
| Medical subset of 6,948 | 29.149 | +0.122 | +0.045 |

Positive numbers mean lower loss. With forecasts fixed, the shared gain ranged from +0.021 to +0.071 across the middle 95% of 5,000 country resamples. Requiring at least $1 million of exports at the endpoint gave +0.046 (+0.026 to +0.067). On the nine medical headings the primary range was −0.054 to +0.145. The secondary range also spanned zero. The 46,132 missing outcomes, revisions to historical trade, common year shocks and uncertainty in model fitting are outside these ranges.

## Replay

With the [Atlas core release](../../data/collections/atlas-v1.json) cached locally, run the following from the root.

```sh
python research/export-entry/transfer_distance.py | diff - research/export-entry/transfer.json
python -m pytest -q research/export-entry/test_transfer_distance.py
```

The script also includes the country’s own history as a control. All 48 reference scores must match the prior DuckDB calculation to ten decimal places. The JSON records raw losses after count and event total. Interval pairs give the gains from splitting and sharing, respectively, at the 2.5th, 50th and 97.5th percentiles.
