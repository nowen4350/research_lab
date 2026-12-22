# Does keeping more digits close the gap?

**Breaking industry-model ties barely changed the lists.** It moved the equivalent of 42.78 of 9,100 slots. Among exporter-years with at least $10 billion in exports, the direct sort still found 2.32 more sustained successes per 100 than the model with ties broken.

[Exploratory protocol](precision-protocol.md) · [Frozen rankings](https://github.com/nowen4350/research_lab/commit/de4850d) · [Scoring code](precision.py) · [Aggregate results](precision.json)

Two comparisons separate the effects of rounding and ordering. Sorting by RCA bands gives all products in the same band equal chances. Sorting by the exact value distinguishes products within those bands. The industry rule can also change the order across bands. Its tie-break variant keeps those strict orderings intact and uses exact values only for identical scores. All four rules use identical eligible products and budgets.

### Confirmed sustained successes per 100

| Population | Industry | Industry with ties broken | RCA bands | Exact RCA |
|---|---:|---:|---:|---:|
| All | 10.48 | 10.49 | 10.36 | 11.20 |
| Ranked | 15.17 | 15.18 | 15.20 | 16.50 |
| ≥$10B | 19.28 | 19.34 | 19.79 | 21.66 |
| ≥$100B | 22.13 | 22.20 | 22.96 | 26.42 |

At the $10B floor, the direct sort gained 1.88 over sorting by bands alone. That difference accounts arithmetically for much of the 2.39 advantage over the original model. Using the same information only on model ties recovered 0.07. Many orders are already strict by then.

For the exact sort against the model with ties broken, the $10B gain ranged from +0.94 to +3.72 in 5,000 paired country resamples with rankings fixed. The missing-label range was +2.32 to +2.41. At $100B the corresponding figures were +1.77 to +6.77 and a fixed +4.23. For the single crossing endpoint, advantages at the two floors were +2.29 and +4.63. See [how these populations were chosen](populations.md) before generalizing. They overlap and were examined after seeing the missingness patterns.

A next comparison should fit continuous starting position directly, and use an untouched cohort. This exercise cannot determine what a model trained with precise values would learn.

## Replay

With the [same Atlas cache](../../data/collections/atlas-v1.json), run from the repository root. Both endpoints are checked against the preceding three rules over the full set of lists.

```sh
python research/export-entry/precision.py | diff - research/export-entry/precision.json
python research/export-entry/precision.py --freeze | diff - research/export-entry/precision-lock.json
```
