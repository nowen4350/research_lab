# Do pooled locality rates transfer to new recipients?

**The test did not establish a gain over the global rate.** For 364 later awards with 0–4 training awards in their purchase group, pooling through product families scores a Brier of 0.207. Raw group rates score 0.420 and the global frequency 0.241. The interval against the global frequency includes zero, so the test committed in advance does not support transfer.

One recipient supplies 19% of those awards. Without it, the gain over the global frequency falls from 0.033 to 0.003.

This is exploratory. The [protocol](transfer-protocol.md) and a [digest of every forecast](transfer-commitment.json) were committed before scoring. The [earlier study](README.md) had already used outcomes from the same year to measure the overall rate.

## Primary result

Lower is better for Brier score and calibration error. The awards come from 229 recipients in 192 groups, and 32.7% were performed in the recipient's state.

| Forecast | Brier | Mean forecast | Calibration error |
| --- | ---: | ---: | ---: |
| Global frequency | 0.241 | 47.4% | 0.147 |
| Raw group rate | 0.420 | 52.4% | 0.352 |
| Pooled to a common prior | 0.254 | 43.7% | 0.171 |
| Pooled through families | **0.207** | 36.7% | **0.047** |

| Family pooling compared with | Brier difference | 95% interval |
| --- | ---: | ---: |
| Global frequency | −0.033 | −0.076 to 0.012 |
| Raw group rate | −0.212 | −0.395 to −0.048 |
| Common prior | −0.046 | −0.103 to 0.006 |

Intervals resample recipients with forecasts fixed. They omit uncertainty from refitting.

## By support

Support counts training awards in the same purchase group. An unseen group has none, and its raw rate falls back to the global frequency.

| Support | Awards | Missing place | Observed | Global | Raw group | Common prior | Families |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 133 | 7 | 39.8% | 0.246 | 0.246 | 0.242 | 0.232 |
| 1–4 | 231 | 16 | 28.6% | 0.238 | 0.520 | 0.261 | 0.194 |
| 5–19 | 115 | 29 | 38.3% | 0.244 | 0.245 | 0.229 | 0.238 |
| 20+ | 128 | 20 | 53.1% | 0.251 | 0.260 | 0.258 | 0.259 |
| All | 607 | 72 | 38.1% | 0.244 | 0.353 | 0.250 | 0.224 |

The last four columns are Brier scores. For unseen groups, family pooling differs from the global frequency by −0.014, with an interval from −0.051 to 0.024. No support band shows a clear gain over the global frequency. [Full scores and calibration bins](transfer-results.json) withhold rates for bins with fewer than ten awards.

## Concentration

- **Planned check.** Counting each recipient equally gives 0.239 for family pooling, 0.247 for the global frequency and 0.314 for raw group rates. The difference from the global frequency is −0.008, with an interval from −0.023 to 0.007.
- **Added after scoring.** Removing the largest recipient leaves 296 awards. Family pooling scores 0.243, the global frequency 0.246 and raw group rates 0.316. The differences are −0.003 (−0.022 to 0.017) and −0.073 (−0.105 to −0.042).

Shrinkage reliably avoids the extreme forecasts that raw rates make from a few awards. The evidence that product families carry useful information about new recipients is weak.

## Coverage and leakage

- **Population.** Of 3,378 first actions, 28 have a recipient outside a US state and 9 were performed abroad. The remaining 3,341 split into 1,676 for training, 986 in the unused gap and 679 for testing.
- **Missing places.** Performance state is missing for 128 training awards and 72 test awards, including 23 in the primary set. Under every possible labeling of those 23, the primary point estimate still favors family pooling, by 0.024–0.037 over the global frequency and 0.191–0.223 over raw rates. These bounds omit sampling uncertainty.
- **Recipients.** Training excludes the test recipient and any recipient sharing a reported parent. This matters because 333 of the 679 test awards went to recipient clusters present in the training period. Undisclosed affiliations would be missed.
- **Time.** Training ends three months before testing starts. Features are the funding agency and product code on the first action. Tests confirm that changing gap or test outcomes leaves every forecast unchanged.
- **Remaining leak.** The archive is an August 2026 snapshot. Of the training awards, 700 were edited on or after July 1, 2025, and their earlier values are unavailable. This is a retrospective test, not a replay of what was visible at the time.

## Limits

- The protocol describes the funding as civilian. The actual filter selects Defense awards with a funding agency code other than 097. It does not represent civilian purchasing.
- The outcome is a match between reported states. It is not evidence of where goods were made or of any supplier relationship.
- The beta-binomial model treats awards in a group as independent. Repeated awards to one recipient violate this and can make the priors too confident.
- There is one time split and one assignment of recipients to folds.

## When should pooling help?

Suppose a group has n > 0 observations. Its raw rate X estimates a true probability t without bias and has variance v. Give a fixed prior mean m a positive weight w. The pooled forecast is (nX + wm)/(n+w). For an independent future binary outcome with probability t, expected Brier loss is t(1−t) plus the forecast’s mean squared error. Pooling changes the latter from v to

```text
(n²v + w²(m − t)²) / (n + w)².
```

The gain is positive exactly when **w(m − t)² < (2n + w)v**. Large sampling noise favors pooling. A distant prior with excessive weight can erase the benefit. With zero observations there is no raw rate to shrink. Our actual comparator falls back to the global frequency.

[Lean](Pooling.lean) checks four algebraic steps in scaled integer units, including the threshold after clearing positive denominators. Run `just verify-transfer` with the pinned Lean toolchain and cached Python dependencies. The unbiasedness, independence and fixed-prior assumptions are inputs to this argument. In the empirical model the family estimate uses the group’s own training data and the estimated weights vary. The theorem cannot certify the fitted model. A useful comparison would estimate family rates excluding the target group.

## Next question

**Do product families carry locality information, or does pooling only learn that sparse groups have a lower rate?** Repeat the comparison on FY2026 first actions, using FY2025 for training and only recipients absent from it. Add a control that shuffles family labels among groups with similar support. Make the recipient-equal score primary. If real families do not beat shuffled ones, a single lower rate for sparse groups is enough. An FY2026 archive for the same awarding department is available locally, but its rows have not been examined.

## Replay

Use the repository's Python environment. The tests need no private data:

```sh
python -m pytest -q research/procurement-locality/test_procurement_transfer.py
```

The full run needs `unzip` and the same `ARCHIVE` as the [earlier study](README.md#replay). It checks the archive and forecast digests, then scores in memory:

```sh
python research/procurement-locality/transfer.py score "$ARCHIVE"
```

In the saved run, reading took 17.2 seconds, fitting and forecasting both variants 0.9 seconds, and scoring with the bootstrap 0.3 seconds. A second run matched every value except timing.

This reproduces the check added after scoring:

```sh
PYTHONPATH=research/procurement-locality python - "$ARCHIVE" <<'PY'
import sys
from collections import Counter
import transfer as t
awards, forecasts, *_ = t.run(sys.argv[1])
rows = forecasts["awards"]
part = [a for a in awards if a.date >= t.TEST_START and a.label is not None]
part = [a for a in part if rows[a.key]["support"] < 5]
top = Counter(a.recipient for a in part).most_common(1)[0][0]
print(t.evaluate([a for a in part if a.recipient != top], rows))
PY
```
