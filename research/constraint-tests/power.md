# When does waiting replace a battery?

**A week of patience buys nothing when the computers are already fully occupied.** On this trace, even 2% extra processing capacity changes that answer dramatically. With one unit arriving each hour and at most one unit processed, every hour of delay leaves an equal debt at the end of the year. A repeatable schedule must pay it back. A faster machine can use power after the shortage.

The [six-turbine study](../delivery-frontier/hours.md) kept the observed 2025 gross output at Colbert and Paradise for existing uses. It subtracted that output from the sum of six individual hourly highs, 1,397 MW. We reuse its [EPA observations, unit identities, hour convention and input checks](../delivery-frontier/grid-files.json). Assuming the units can attain those highs at will is generous. The implied 1.174 GW mean margin misses 1 GW in 2,162 hours. Instant starts, fuel, station use, reserve obligations, transmission and actual dispatch all need field data.

## Spend flexibility once

Release work equivalent to **1 GWh of electricity every hour**. Let it wait up to D additional slots. Count work in electricity at a fixed conversion rate and process oldest first. Divide jobs arbitrarily, serve new arrivals in their release slot, spill freely and repeat the year with the same queue and battery charge. The store is lossless with unlimited charging and discharging power. P bounds processing per hour at full utilization. It includes neither a separate idle draw nor start costs. These are scenario assumptions. Interactive inference, synchronized GPU jobs, failed attempts, nonlinear utilization and network constraints can break them.

The table gives minimum ideal energy storage in GWh. Values use the individual highs and round up to the next kWh before display. The [full table](queue-results.json) contains 98 calculations and an alternative ceiling of 1,393 MW based on the highest simultaneous output.

| Maximum processing per hour | No delay | One day | One week | Twelve days |
| ---: | ---: | ---: | ---: | ---: |
| 1.00 GWh | 193.067 | 193.067 | 193.067 | 193.067 |
| 1.10 GWh | 193.067 | 169.067 | 39.325 | 2.274 |
| 1.15 GWh | 193.067 | 169.067 | 34.071 | 0.323 |
| 1.20 GWh | 193.067 | 169.067 | 28.821 | 0 |
| 1.25 GWh | 193.067 | 169.067 | 25.067 | 0 |
| 1.397 GWh | 193.067 | 169.067 | 25.067 | 0 |

With no battery, clip the available generation to P **before** summing it. A 1.10 GW machine loses 211.738 GWh over the year even with unlimited waiting. The first integer kW that breaks even is 1,133,893. At that rate a queue must still hold 299.432 GWh, requiring 300 additional slots at whole-hour deadlines. Even at 1.25 GW it must hold 250.306 GWh. Adding compute has a limit. For a one-day deadline, even infinite compute cannot overcome a 193.06701 GWh winter deficit with only 24 GWh of permitted backlog.

## How much is another megawatt worth?

In the one-week case we recovered the [whole piecewise linear curve](week.json) from 1 to 1.397 GW. The slope gives energy saved, before assigning prices. For example, with the individual highs,

- From 1,000 through about 1,015.844 MW each added MW saves **7.604 GWh** of storage. The schedule needs to catch up across the rest of the year. At 1,020 MW it needs about 62.2 GWh.
- From 1,107 through about 1,235.756 MW each added MW saves **0.105 GWh**. The binding interval is January 6 at 6 am through the hour starting February 23 at 9 am, fixed Central Standard Time. Count 210 hours at the processing cap and the other 946 hours at 678.3572 GWh combined. The latter hours form two runs, each able to draw at most one full battery. With E in GWh and P in GW, the inequality is **210 P + 2 E + 678.3572 + 168 ≥ 1,156**.
- Above that point the same winter interval counted entirely against energy forces **E ≥ 25.06701 GWh**. This bound is attainable. Under the simultaneous ceiling the final floor is higher at 29.69101 GWh and the bend comes earlier at 1,209.737 MW.

These figures are scenario-specific physical trade-offs. Compare the incremental cost of available processing with storage only after pricing the actual deadline, idle load, battery power, site and cooling. The analysis supplies no price or reliability guarantee.

## Why the bounds hold

[Flexible load as virtual storage](https://arxiv.org/abs/2404.19387) has a substantial literature. Gao and colleagues consider online purchasing. Our narrower question is exact feasibility on a fixed trace. A four-slot example shows why adding flexibility in energy units needs care. If supply is 4, 0, 0, 0, work arrives at 1 and processing is capped at 2, a battery of at least 2 is essential even with endless patience. Battery size plus allowed backlog must also reach 3. Together these conditions suffice.

The following are the reusable results. Slot boundaries run from 0 through n. In [Shiftable](../../proofs/ResearchLab/Economics/Shiftable.lean), `queue_iff` gives the combined energy and backlog budget when processing has no ceiling. With zero storage, `capped_iff` reduces the problem to the [cyclic deficit test](../delivery-frontier/storage.md) on clipped supply. Both require nonnegative inputs and allow a choice of repeating initial state.

With both limits, [JobQueue](../../proofs/ResearchLab/Economics/JobQueue.lean) tracks b, work waiting, and d, work waiting plus unused storage space. `balance` expands the conservation law. Given arrivals a and power g, the updated b is the maximum of 0, b+a−P and d+a−g−E. The updated d replaces the last term by d+a−g. This is a feasible way to serve as much as possible and save what remains. `step`, `least_step`, `legal` and `optimal` show it minimizes both coordinates at each cutoff given the initial state.

One pass maps each output coordinate to a maximum of constants and shifted input coordinates (`next_row`, `rows`). If a repeating plan exists, no closed path through those two coordinates can accumulate a positive increment. Starting with a full battery and no queue, two passes suffice to reach a fixed point (`twice`). The exact test `cycle_iff` requires the third pass to close and satisfy every boundary limit, including the year boundary. `average_le` concerns a separate experiment with **empty** initial storage and an empty queue. It bounds the [effect of averaging profiles](composition.md).

[QueueBounds](../../proofs/ResearchLab/Economics/QueueBounds.lean) proves monotonicity in the three resources (`more`), the fully occupied case (`flat_iff`) and feasibility between any two feasible designs (`mix`). At each hour select either its processing cap or its power. Each run of hours counted against power may use at most E extra. Summing the one-step inequalities (`debit_le`) shows that these allowances plus the final backlog limit must cover arrivals over any window ending with the queue coordinate (`window_bound`). On a closed loop the initial and final states cancel (`loop_bound`).

[WorkPower](../../proofs/Studies/WorkPower.lean) proves the four-slot example (`pulse_iff`), the cumulative deadline identity at uniform arrivals (`delay_iff`) and the conditional floor for one day (`winter_floor`, kWh). The deadline identity starts without carried work. For periodic service take the service history back at least D slots, process oldest first and allow the corresponding prior arrivals. A backlog at most D times the hourly arrival means all work through D slots ago is complete. The input deficit uses indices [126, 1282) and is checked from the hourly files.

## What was checked

[The solver](job_queue.py) uses integer arithmetic. [The replay](queue_power.py) checks the older study and both ceilings, compares the no-store case with the separate interval test, and uses explicit physical state updates to check the minimum feasible integer kWh and its predecessor when positive. [A second algorithm](queue_bounds.py) maximizes a necessary inequality over within-year windows and closed loops. The search may omit a wrapping window. Each inequality it does find is valid. It excludes one kWh less for **all 89 positive minima**. The other nine cases work at zero.

[The curve calculation](queue_curve.py) adds violated lower bounds at candidate vertices. It checks that each final vertex admits a schedule with exact rational arithmetic scaled to integers. Linear interpolation proves feasibility between vertices and the active inequality excludes everything below each segment. This establishes 11 segments for the individual highs and 10 for simultaneous output. Times, chosen cuts, arithmetic and solver implementations are checked outside Lean. [Small exhaustive tests](test_job_queue.py) cover 18,360 cyclic decisions, 19,683 variable-arrival prefix comparisons and 1,458 explicit flag enumerations. See [replay instructions](README.md).

A useful field test would give a scheduler actual release times, completed service, deadlines, idle power and metered availability. A departure from the ideal bounds with those quantities audited would challenge a constraint or unit conversion. A planner cannot treat a battery's nominal energy as a measured time shift.
