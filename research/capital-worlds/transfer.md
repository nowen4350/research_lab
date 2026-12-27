# What carried over to a second market window?

**Previous use predicted the division of work better than price or speed.** A second provider improved measured coverage, while an extra headquarters requirement gave up one of the four recoveries. A supplier's recent activity failed as a hard capacity limit. The first two windows are short and from the same Sunday. They contain no observed national service interruption.

[Study](hosts.md) · [Quote plan](hosts-plan.md) · [Activity plan](workload-plan.md) · [Transfer plan](transfer-plan.md) · [Scores](host-follow.json) · [Checks](hosts.md#checks)

## The old price ceiling

Use the 89 exact versions, the original 25% spending allowance and the same provider names and tags. An earlier selection succeeds if any of its routes is still an eligible ordinary offer, is under the old ceiling and has at least 99% reported half-hour uptime in the second check. An absent reading cannot certify service. The ceiling is inclusive. No actual capacity was reserved.

The [selected routes digest](host-choice.json) covers 415 selections across four rules. Both API passes returned all 89 files with dates close to the request. The date differences were 3,662 to 3,663 seconds. The new pass had 792 endpoints and 663 eligible ordinary offers. Neither API pass provided usable speed on ordinary offers, so zero meet the strict combined history check through this channel.

| Decision made at first pass | Still listed | Within old ceiling | Also meets uptime | C | U |
|---|---:|---:|---:|---:|---:|
| Cheapest | 88 | 88 | 81 | 59 | 22 |
| Highest recent uptime | 88 | 88 | 81 | 59 | 22 |
| Cheapest plus next affordable provider if available | 89 | 89 | 85 | 63 | 22 |
| Cheapest plus affordable provider in a different known country if available | 89 | 89 | 84 | 62 | 22 |

**One of three calls held.** Recent uptime tied instead of winning. Only two single selections changed. Adding a different provider recovered four versions, exceeding the minimum of two. A different headquarters failed to recover as many. The difference disappears on the 21 versions with the option of a genuine cross-country pair. Both paired rules get 21/21 versus 18/21 for either single. Only 38 versions offered a second affordable provider in the first place.

On the 76 versions where every selected tag was present with a reported uptime in the second view, every rule got 75. The measured benefit came in the group with incomplete records. Restricting to those 76 after the fact removes one reason to have a backup. An unrestricted second choice among all later quotes within the old ceiling would get 85. The original provider pair had already reached that count. No causal performance effect or guarantee follows.

## Which route will people use?

The comparison pages are separate from the listing API. The first download ran 12:09:52–12:11:17 UTC and the second 12:59:40–13:01:06. All 89 embedded update stamps were at least 30 minutes apart. Minimum, median and maximum differences were 48.1, 50.3 and 54.0 minutes. The timestamps were within two minutes of the request on 58 and 88 pages respectively. Fresh page stamps cannot prove fresh measurements upstream. In this sample the two reported count windows appear separated.

Exclude the earlier pilot version and require two observed affordable routes with positive version totals in both windows. The [forecast digest](workload-lock.json) covers 150 candidate routes across 88 versions. Thirty-seven versions with 99 routes enter the primary score. Their counts changed from 1,966,849 to 1,898,586. Measure error as half the sum of absolute differences in provider-tag shares within a version, then average versions equally. A distance of 0.10 means ten percent of the probability mass would have to move. No capacity inference is needed.

| Locked comparison | Versions | First rule error | Second rule error | First wins / losses / ties |
|---|---:|---:|---:|---:|
| Prior use against uniform | 37 | 0.10494 | 0.31212 | 29 / 7 / 1 |
| Uniform against cheapest ties | 37 | 0.31212 | 0.49650 | 25 / 11 / 1 |
| Prior use against speed weights | 33 | 0.08585 | 0.23840 | 26 / 7 / 0 |

All three directional calls held. Requiring speed for every compared route changes the sample. Deleting the one unchanged eligible count leaves the scored comparisons unchanged. The descriptive mean errors for prior use versus uniform are 0.108 versus 0.302 on 29 C versions and 0.094 versus 0.348 on eight U versions. User settings, contracts, task quality and the marketplace's own routing can all create persistence.

## Can traffic establish capacity?

The [third lock](transfer-lock.json) includes all 657 ordinary routes with initial counts. Use the 656 that also report later counts for the same version and tag. The provider cap is twice the first total on those same routes. Each demand in the later window first tries to stay with its provider. Then allow it to use any original ordinary provider for the same model with room.

| Test | Result | Call |
|---|---|---|
| Over 10% of positive providers exceed double | 4/71 or 5.63% | Miss |
| At least 90% of later volume fits in place | 12,757,250 / 12,812,225 or 99.57% | Hit |
| At least half the excess can be reassigned | 54,975 / 54,975 | Hit |

The matched initial count was 13,024,002. All 71 suppliers initially had positive counts. Even among 64 with at least 10,000 first counts, two exceeded double. Two of 656 route counts were unchanged. Removing those two leaves the four exceptions and the aggregate excess unchanged. Removing the pilot separately leaves 4/67 above double and all 39,124 excess counts assignable.

An actual later report above a multiple refutes a universal cap on the same reported count. It cannot distinguish idle capacity, expansion, changed request length, sampling or a change in the mix of other work. The successful hypothetical reallocation does not show that the work migrated. All the traffic counted above the hypothetical caps was already reported somewhere.

## Rerun the stress

Hold the **original offers** fixed for this comparison. Recompute both the volume to serve and the hypothetical capacity per provider using the second counts. It differs from [the contemporaneous second directory audit](host-records.json), where the list of eligible routes can change too.

| C cases, capacity twice observed | First, outside US | First, outside CN and SG | Later, outside US | Later, outside CN and SG |
|---|---:|---:|---:|---:|
| All ordinary | 53.92% | 99.91% | 56.78% | 99.90% |
| Within 25% | 60.68% | 69.41% | 67.20% | 64.89% |
| Within 25%, excluding the pilot | 70.60% | 64.41% | 71.49% | 62.64% |

On ordinary offers the later denominator is 11,129,477. On affordable offers it drops from 3,505,613 in the first window to 3,121,673 in the second. The latter comparison **reverses**. At first the US exclusion serves 305,772 fewer counts than the alternative. Later it serves 72,059 more. Remove the pilot and the corresponding advantages are 186,692 and 259,753. The pilot's contribution to the change in this contrast is 304,770 out of 377,831, about 81%. This is a deletion diagnostic on a nonlinear allocation, not a causal estimate. The screened sample can understate exposure to US suppliers in the larger market.

## Reproduction

The first listing protocol and population were sealed in `bf91e7a` before collecting the selected endpoints. The timed selection was sealed in `61d8443`. The supplemental page protocol was committed in `c63fa2f`. An initial request path returned redirects. Only the public page address was corrected before successful collection. The [first-page prediction](workload-lock.json) was sealed in `c05eada`, the transfer in `6d07b69`, and the [scorer](host_follow.py) in `8324427` before collecting the later data. The [tests](test_host_follow.py) check old ceilings, window boundaries, missing values, zero loads, the pilot exclusion and changed offers. The [flow engine](host_load.py) checks schedules against cuts. No test is a measurement of service after an embargo.
