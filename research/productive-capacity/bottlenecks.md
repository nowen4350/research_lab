# Can a faster kitchen release a factory shift?

**Start with the shifts the plant can use.** In a 180-day simulation, training two groups instead of eight delivers the same factory output and keeps 174,240 hours available for food service. That is a result of a parts limit. At higher material supply the extra training can pay.

The [factory study](labor180.md) compares new entrants, conversion and staffing. The [food study](food180.md) compares costs at unchanged volume and grade. The [software and bargaining study](scarce180.md) asks who captures the gain when creating software is free and execution still costs money. All three use [the same trade scenario](../trade-stop/stop180.md) where relevant. None estimates the probability of a shutdown or a training success rate during one.

## A shift has a date

Suppose volunteers previously worked 28 hours a week in food service. A 30-day refit has 300 stations and material for **80** qualified operators. Each group of 100 trains for 21 days. Graduates stay available until day 180. Apply the [specified learning curve](labor180.md#when-materials-bind), pass rate and training calendar to both rosters.

| Consecutive classes | Factory post-days | Food hours displaced | Peak absence, hours/week | Original food hours/week needed at full alignment | At half alignment |
|---|---:|---:|---:|---:|---:|
| Two | 11,238.4 | 111,840 | 5,040 | 55,440 | 110,880 |
| Eight | 11,238.4 | 286,080 | 18,480 | 203,280 | 406,560 |

One factory post-day is 40/7 standard hours of accepted work. Half alignment means only half the time freed is usable in the right shift, skill and place. Food service continues at its original volume with the same menu and wait standard. Staff on call for the plant are unavailable at the restaurant.

A **10% increase in meals per labor hour** across the relevant operation saves 1 − 1/1.10 = 1/11 of the original hours. If a fraction *f* of that saving is usable, covering *H* hours of peak absence requires at least 11*H* / *f* hours of weekly work before automation. At 60,000 hours a week, full alignment covers the smaller roster. Half alignment fails. Without removable shifts, the time saving supports no transfer. A payroll cut of 10% can come from different hours, wage rates or worker mix and cannot be substituted into this calculation.

## What could reverse the decision?

* **More parts arrive.** Training takes time. Preparing additional graduates before arrival could raise output. At the original [300-post refit](labor180.md), a partial seventh class already helps. Recheck priorities against dated inbound commitments and the value of keeping a reserve.
* **The restaurant expands.** More customers, shorter lines or extra quality checks can consume the saving. Pay and gross sales cannot reveal released capacity. Measure the original basket, throughput by shift, actual clock-outs, paid replacements and refused shifts.
* **People can switch back.** Allowing graduates to take restaurant shifts between calls reduces the hours needed. Get the release rule, notice and travel time before assuming that option.

Test a roster against day-by-day hours after a paid, voluntary trial. A week with enough total time but an uncovered service interval rejects full alignment. A separate forecast would require a joint distribution for recruitment, instructor availability, actual parts and transferability. Do not count a freed hour twice as spare capacity at both sites.

## Checks

Run `just verify-bottlenecks` from Git. The [calculation](bottlenecks.py) and [tests](test_bottlenecks.py) read the [saved rosters](labor180.json) and compare their material limits with the [Lean inputs](scarce180.json). `just verify-proofs` checks the [eight comparison rows](../../proofs/CheckScarceInputs.lean), including the material ceiling. The scheduling and cross-industry assumptions remain separate.

Run `just verify-bottlenecks-data .local` with the 88 [archived files](bottleneck-files.json) in `capacity-180/work/` and the two [production-v1](../../data/collections/production-v1.json) archives in `collections/`. The inputs include national job transitions and 58 CPS months. The [source reader](bottleneck_data.py) checks files and passages. Read the [dependency graph](../../frontier/lineage/bottlenecks.json) before changing the training calendar. [bottlenecks-v1](../../releases/bottlenecks-v1.json) pins the four [offline checks](../../releases/#software-and-power).
