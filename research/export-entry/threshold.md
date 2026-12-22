# A sort recovers most of the model's advantage

**Just sorting by closeness to the threshold recovered 95.9% of the industry model's gain over random selection.** The lists differed substantially. Sorting reassigned about 4,189 of 9,100 places in expectation. Its confirmed yield trailed industry in three of four periods. We cannot establish that either rule is superior under missing outcomes.

[Protocol](threshold-protocol.md) · [Frozen selections](https://github.com/nowen4350/research_lab/commit/08947d3) · [Code](threshold.py) · [Results](threshold.json)

The [previous experiment](leads.md) selects ten products in each of 910 country-year lists. Candidates all start below a revealed comparative advantage (RCA) of one. The direct sort ranks products by current RCA, highest first. A second sort uses just the coarser RCA bands from the model. Neither uses training outcomes. Earlier work on these same cohorts motivated this exploratory comparison.

| Ranking | Confirmed crossings per 100 | Also ≥$1M exports | Share of gain over uniform |
|---|---:|---:|---:|
| Uniform | 4.62 | 2.55 | 0% |
| RCA bands | 24.74 | 17.39 | 92.1% |
| Exact RCA | 25.58 | 18.27 | 95.9% |
| Industry | 26.47 | 18.21 | 100% |

The fraction divides the sort's improvement over uniform by the industry's improvement over uniform, using unrounded confirmed yields. This measures relative performance on these lists. It cannot establish what part of a model's mechanism is causal.

Exact sorting changed confirmed hits per 100 by −0.15, −2.26, −1.20 and +0.02 across the four cohorts. The pooled difference was −0.90, with a central 95% range of −1.82 to +0.03 from 5,000 paired country resamples holding selections fixed. Allowing either label for every missing endpoint gave −3.23 to +2.58. For the additional dollar floor the observed difference was +0.05 with a resampling range of −0.67 to +0.80.

A single crossing favors products near the line. A stronger test of persistence would require a substantial export value and repeated crossings in later years, retaining the same slots and reporting missing follow-up. Even that would measure trade persistence rather than specific production facilities or supplier availability.

## Replay

With the same private [Atlas core release](../../data/collections/atlas-v1.json), run from the root. The scorer checks that the previous industry and uniform results match in every cohort. The second command verifies the commitment separately.

```sh
python research/export-entry/threshold.py | diff - research/export-entry/threshold.json
python research/export-entry/threshold.py --freeze | diff - research/export-entry/threshold-lock.json
```

The vector order matches [the shortlist report](leads.md#replay), with the two resampling intervals now for the exact sort against industry.
