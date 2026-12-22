# Which earlier scan helps separate growth from error?

In real repeated aneurysm scans, allowing growth to vary between people improved forecasts on held-out participants. The test could not tell whether a scan from months earlier helps more than one from weeks earlier. This describes forecasts in one old cohort. It must not guide care or scan timing.

## Check it

From the repository root, with the [locked environment](../../pyproject.toml) active. The tests use invented scans and need no download.

```bash
python -m pytest -q research/growth-feasibility
```

To replay the scores, download the 1 MB package. The loader refuses any other version.

```bash
mkdir -p .local/growth-aneurysm/download
curl -L -o .local/growth-aneurysm/download/msm_1.9.tar.gz https://cran.r-project.org/src/contrib/msm_1.9.tar.gz
python research/growth-feasibility/aneurysm.py score .local/growth-aneurysm/download/msm_1.9.tar.gz | diff - research/growth-feasibility/aneurysm-results.json
```

`develop` in place of `score` shows the development half. `freeze` rebuilds [the lock](aneurysm-lock.json).

## Data

The `aneur` table in [msm 1.9](https://cran.r-project.org/package=msm) (GPL-2 or GPL-3) has ultrasound diameters for 838 men in a screening trial, described by [Jackson and others (2003)](https://doi.org/10.1111/1467-9884.00351). Most rows say only "normal", stored as 29 mm. We use measured sizes from the first at or above 30 mm. The [protocol](aneurysm-protocol.md) gives the rules. The package's documentation labels the sizes in cm, but the values fit mm.

A fixed hash puts half the participants in the held-out group. Models are fitted on 70 people in the other half.

## Reading error

Scans under 0.3 years apart give an error estimate that barely depends on growth.

| Half | Pairs | Error SD | Robust SD | Changes of 10 mm or more |
| --- | ---: | ---: | ---: | ---: |
| Development | 141 | 3.7 mm | 2.1 mm | 7 |
| Held out | 198 | 4.0 mm | 2.1 mm | 16 |

The gap between the two estimates shows heavy tails. A few large jumps dominate the ordinary SD. These pairs are separate visits, so they include real short-term change and recording mistakes as well as reader error. In a later study of 63 men with mostly normal aortas, two observers [differed by 2 SD of 2.3 mm](https://pubmed.ncbi.nlm.nih.gov/26902935/), or about 0.8 mm per reading. Only its abstract was read, from local snapshot `full-pubmed26n1767-e21942ab6af869c6`. Same-session agreement would understate the error in this cohort.

## Near or far

Each forecast is for the first reading 0.75 to 2.5 years after the latest scan. The near scan is under 0.3 years before the latest one and the far scan at least 0.75 years before. All rows use the same 91 targets from 22 held-out people. People count equally.

| Scans used | Log score | Mean absolute error | 90% interval coverage |
| --- | ---: | ---: | ---: |
| Latest only | −3.53 | 4.5 mm | 85% |
| Latest and near | −3.39 | 4.2 mm | 88% |
| Latest and far | −3.41 | 4.3 mm | 82% |
| All three | −3.36 | 4.1 mm | 86% |

The far scan's gain over the near scan is −0.03, with a 95% interval from −0.11 to 0.06. **The main test is inconclusive.** The development half had leaned the other way, at 0.11. Neither extra scan clearly beats the latest scan alone.

The fitted model suggests why. The two scans help with different things.

| Extra scan, model only | SD of growth rate, mm a year | SD of a reading one year ahead |
| --- | ---: | ---: |
| None | 1.76 | 5.5 mm |
| Same-day repeat | 1.76 | 4.8 mm |
| 0.25 years earlier | 1.76 | 4.9 mm |
| 1 year earlier | 1.67 | 5.2 mm |

A repeat sharpens the current size and says nothing about growth. An older scan says something about growth, but with this much error a year is too short to say much. The table contains no same-day repeats, so that row is untested.

## All held-out forecasts

These use every earlier scan for 357 targets from 64 people. The last two columns concern readings of 45 mm or more, a category boundary in the source table.

| Model | Log score | 90% interval coverage | Predicted share | Observed share |
| --- | ---: | ---: | ---: | ---: |
| Error only | −3.43 | 90% | 17% | 24% |
| Common growth rate | −3.31 | 90% | 23% | 24% |
| Growth rate varies | −3.18 | 89% | 23% | 24% |
| Rate varies and wanders | −3.19 | 89% | 23% | 24% |

Varied growth beats error only by 0.24 (0.09 to 0.42). We added this interval after scoring. Its average loss is also lower than flagging everyone or no one when a miss costs 1, 4 or 9 false flags. [The results](aneurysm-results.json) list each loss.

For 14 people first seen at 40 mm or more, a model fitted only to smaller aneurysms covers 87% (75% to 97%). The model fitted to everyone covers 84% (70% to 96%). That is too few people to show whether the shift matters.

## Limits

- The table names no sites or subtypes, so the site part of the original question remains open.
- The near-and-far comparison has 22 people. Close scans were mostly given to people with larger aneurysms, so it does not represent everyone.
- Follow-up is informative. There is no later target for 107 of 223 scans at or above 45 mm, against 87 of 328 below it. Surgery is one likely reason. The scores cover only people who were scanned again.
- Starting at the first size of 30 mm or more favours readings that happen to be high.
- The models assume normal error and steady growth. The heavy tails contradict the first.
- The freeze commit contained one failing test with a wrong expected count. The test was corrected after scoring. The predictions and planned scores did not change.

**Next check:** find a cohort with named sites and same-day repeats. Fit a heavy-tailed error model here first, then freeze it and score it there. These held-out participants have now been used.
