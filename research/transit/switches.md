# Should last December change which flights we check?

**Keep the earlier rule for this comparison.** Learning from the previous December made the model predict far too many useful new alerts. It expected 238 correct raises and 55 false alarms on its chosen flights. We saw 162 and 95. The new rule lost 14 net points to its predecessor. Even the most favorable labels for missing arrivals cannot reverse that loss.

We [specified the test](switch-protocol.md) and [froze the choices](https://github.com/nowen4350/research_lab/commit/eb11489) before scoring December 2014. The first model learned from January through October 2013, excluding the eight test destinations. The new one uses December 2013 to adjust the probability of each kind of change for each destination and context, with 100 prior observations from the original model. Both use exactly the same alert decisions given a signal. Only who gets checked changes.

## What changed on the same 1,675 reservations?

| Estimate on the new queue | Correct raises | False raises | Correct withdrawals | New misses | Unavailable | Gross points |
|---|---:|---:|---:|---:|---:|---:|
| Original | 179.9 | 53.4 | 252.3 | 23.2 | 45.0 | 669.3 |
| December adjustment | 237.6 | 54.5 | 256.4 | 24.2 | 53.4 | 842.2 |
| Observed | 162 | 95 | 248 | 35 | 15 | 534 |

Unchanged decisions fill the remaining slots. On observed pairs, raises saved 391 points (3 × 162 − 95), withdrawals saved 143 (248 − 3 × 35). Each reservation cost 0.05 points regardless of availability. Of 6,764 schedules, 69 lacked a departure signal and another nine lacked a matching arrival label. We count no gain for these rows and bound the effect of both labels for those nine.

## Would a different queue have helped?

| Queue | Net points above schedule | New queue advantage per 100 schedules | Range leaving one destination out |
|---|---:|---:|---:|
| December adjustment | 450.25 | — | — |
| Original expected savings | 464.25 | −0.207 | −0.989 to +0.717 |
| Closest decisions | 438.25 | +0.177 | −0.420 to +1.000 |
| Uniform random, expectation | 405.83 | +0.657 | −0.195 to +1.746 |
| Schedule only | 0 | +6.657 | +5.772 to +7.758 |

The missing-label bounds against the old rule are −0.222 to −0.163 per 100. Leaving Boston out flips that comparison. Leaving Denver out makes uniform selection better than the new rule. These omissions hold the daily allocations fixed and measure sensitivity to geography. They are not confidence intervals. The [aggregate results](switch-results.json) give the estimate and both missing-label endpoints in that order for each omission.

This is one month of reconstructed schedules and illustrative losses. There is no evidence here of what a dispatcher would actually do or save. Next test whether an adjustment helps consistently across several Decembers with different levels of disruption.

## Replay

With the [2013 inputs](README.md) and the 2014 archive cached, run the last line. To fetch the additional [BTS December archive](https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2014_12.zip), run both. Conversion splits the records and checks their digests. The ranking uses only the new schedule and the 2013 history.

```sh
python research/transit/switches.py --download | diff - research/transit/switch-lock.json
python research/transit/switch_scores.py | diff - research/transit/switch-results.json
```
