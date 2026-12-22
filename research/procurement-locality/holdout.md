# Do product families predict locality for new recipients in FY2026?

**Not supported, and the test was too small to rule out a modest gain.** Only 27 labeled awards to 21 new recipient clusters fell in sparse purchase groups. Family forecasts scored a Brier of 0.286, against 0.282 for a rate based on support alone and 0.300 for shuffled families. Both paired intervals include zero. One overall FY2025 rate did better than all of them, at 0.249.

This is the held-out test for `worlds.transfer`. The [protocol](holdout-protocol.md), code and [FY2025 fit](holdout-model.json) were committed first. A [digest of every forecast](holdout-commitment.json) followed, made without selecting performance fields. Outcomes were then scored without tuning.

## Primary result

Each recipient cluster counts equally. Lower is better. The equally weighted same-state rate was 59.5%, while the support rates learned in FY2025 were 39–41%.

| `family` compared with | Its Brier | Difference | 95% interval, recipients | Range over missing labels |
| --- | ---: | ---: | ---: | ---: |
| Support rate | 0.282 | +0.004 | −0.033 to 0.041 | −0.004 to 0.015 |
| Shuffled families | 0.300 | −0.014 | −0.045 to 0.017 | −0.014 to −0.006 |
| Own group, no family (secondary) | 0.299 | −0.013 | −0.046 to 0.019 | |
| Global rate (secondary) | 0.249 | +0.037 | −0.020 to 0.097 | |

The real families beat 199 of 200 permutations (p = 0.01). That test holds these 21 clusters fixed, so it does not show the gain would recur with others. It was secondary and does not change the verdict. The missing-label ranges omit sampling error.

## Coverage by support

| Training awards in group | Eligible | Missing label | Scored | Family | Support | Shuffled | Global |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 11 | 4 | 7 | 0.270 | 0.258 | 0.260 | 0.250 |
| 1–4 | 23 | 3 | 20 | 0.293 | 0.291 | 0.315 | 0.249 |
| 5–19 | 25 | 11 | 14 | 0.154 | 0.236 | 0.134 | 0.253 |
| 20+ | 37 | 18 | 19 | 0.256 | 0.244 | 0.257 | 0.249 |

The first two rows are the primary set. For unseen groups, where families must do all the work, the estimate goes against them. At 5–19 awards, real families did worse than shuffled ones.

## Exclusions

| FY2026 first actions | Awards |
| --- | ---: |
| In the filter | 398 |
| Recipient cluster already in FY2025 | −300 |
| Recipient outside a US state | −1 |
| Forecast | 97 |
| Performed abroad, removed at scoring | −1 |
| Missing performance state | −36 |
| Scored at any support | 60 |

No award repeated from FY2025, had two first actions, or lacked a recipient or product code. Training used 3,077 labeled FY2025 awards to 1,609 clusters, after dropping 28 with a recipient outside a US state, 9 performed abroad and 264 without a label.

## Leakage and revisions

- **Separation.** Any link through a reported parent in either year excludes a recipient. Undisclosed affiliations could remain. "New" means absent from FY2025 first actions in this filter. The recipient may have older awards or other Defense contracts.
- **Family estimates.** They exclude the target group. A sibling can be the same product code bought by another agency.
- **Snapshot.** Both archives date from August 2026. Of the training awards, 1,007 were edited after the test period began, and awards from July to September 2025 may not have been public by then. Training only on the 1,691 awards that pass a [vintage check](holdout-protocol.md#test) selected **no family adjustment at all**. Its family and own-group forecasts are identical, and it scored 0.242 against 0.247 for support on 37 awards.
- **Test edits.** Seven of 97 forecast awards were edited at least 90 days after the action. Seven of the 96 kept at scoring had a later FY2026 action, and none changed its label.
- **Publication delay.** Through April 30, 2026, 21 awards give the same verdict: +0.011 against support (−0.030 to 0.052) and −0.018 against shuffled (−0.054 to 0.020).
- **Weighting.** Counting awards equally also leaves both intervals across zero. [All scores](holdout-results.json) include intervals that resample families.

## Limits

- **Size.** The filter kept 3,378 first actions in FY2025 and 398 in FY2026. We checked this with feature fields before scoring. No row lacks a funding agency code. The archive thins sharply from mid-May 2026, but matching first actions were already scarce in October 2025, at 14 against 151 a year earlier. We did not find the cause. The two years may not represent the same population.
- **Power, added after scoring.** Taking the development gains at face value and this test's spread between recipients, 80% power would need roughly 900 clusters against the support rate and 14,000 against shuffled families. The second number says any family signal of that size matters little for forecasts.
- **Missing labels.** They cover 36 of 96 awards overall and 7 of 34 in the primary set.
- **Meaning.** The slice is Defense-awarded contracts with a funding code other than 097. The outcome compares reported states and does not show where goods were made.
- **Process.** The first forecast run crashed in a descriptive count and printed no counts or forecasts. The fix was committed before the forecasts. It did not change the model or scoring.

## Next check

Do not reuse these outcomes to tune another family model. A larger test needs contracts awarded by civilian agencies, with the protocol fixed first. Explain the fall in FY2026 volume before treating the two years as comparable.

## Replay

The tests use synthetic data:

```sh
python -m pytest -q research/procurement-locality/test_holdout.py
```

The full replay needs `unzip` and both archives. It writes nothing to disk, checks the fit and forecast digests, and should print the saved results:

```sh
python research/procurement-locality/holdout.py score "$FY2025" "$FY2026" |
  diff - research/procurement-locality/holdout-results.json
```

`fit "$FY2025"` and `commit "$FY2025" "$FY2026"` reproduce the two earlier files.

| Input | SHA-256 |
| --- | --- |
| `FY2025_097_Contracts_Full_20260806.zip` | `f8b8bb48e7d4652fe271dc39c25352ec058a694a985633f4d76c9b3c830a81d9` |
| `FY2026_097_Contracts_Full_20260806.zip` | `a0cb7f4f93f40b22c459045dd0a06e138f25b7c19046966f17e6011fbfdedab5` |
