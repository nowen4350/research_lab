# How much storage turns uneven supply into a constant load?

[Storage without curtailment](../data-centers/hourly.md#a-limit-we-can-prove) · [Proof](../../proofs/ResearchLab/Economics/CurtailedStorage.lean) · [Application](../../proofs/Studies/CurtailedStorage.lean)

**The store must cover the largest cumulative shortfall over consecutive hours, including a run that crosses from the end of the cycle into its start.** If total supply also covers total load, that size is enough. This is a result about an ideal store. It uses no measurements.

## The test

Hour $t$ of an $n$-hour cycle has $g_t$ MWh of extra supply and a constant extra load of $q$ MWh. The cycle repeats. A store of $C$ MWh can serve the load in every hour exactly when both conditions hold.

1. **Enough energy.** $\sum_t (g_t-q)\ge 0$ over the whole cycle.
2. **No gap too deep.** For every run of consecutive hours, $\sum (q-g_t)\le C$. A run may start late in one cycle and end early in the next.

An empty run counts, so $C$ cannot be negative. When the first condition holds, the smallest store is the largest sum in the second. When it fails, no store is large enough.

## Four hours

Supply is 0, 3, 2 and 0 MWh. The load is 1 MWh each hour. These numbers are invented.

| Hour | Supply | Supply less load | Level at start, 2 MWh store | Spilled |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0 | −1 | 1 | 0 |
| 2 | 3 | +2 | 0 | 0 |
| 3 | 2 | +1 | 2 | 1 |
| 4 | 0 | −1 | 2 | 0 |

The level ends at 1, where it began. Inside the listed hours no run is short by more than 1 MWh. Hour 4 and the next hour 1 together are short by 2. **The store needs exactly 2 MWh.** Checking the day on its own would suggest half that.

## Why it is exact

**Necessary.** Over any run the level falls by at least the run's shortfall. It starts no higher than $C$ and ends no lower than zero. A repeating level also cannot lose energy over a full cycle.

**Sufficient.** Start full, keep everything that fits and spill only when full. Take the level reached after one cycle as the new starting level. The same rule then returns to that level after every cycle, and the two conditions keep it above zero throughout. No stored energy has to be thrown away.

## When it applies

- The store loses nothing and can charge or discharge at any rate.
- The starting level can be chosen, and the same hours repeat forever with known supply.
- Surplus can be spilled freely. Nothing else serves the load.
- Supply within an hour is available evenly enough to serve that hour's load.

Losses, power limits, outages or forecast error can only make the task harder, so for the same hours the ideal size is a **lower bound** on a real store. If the hours are not a true cycle, joining the last to the first is an assumption about what comes next. A pass here says nothing about grid access, contracts or the cost of the store.

The [earlier result](../data-centers/hourly.md#a-limit-we-can-prove) allowed no curtailment. It needed supply to equal load over the cycle, and the store had to hold the full swing of cumulative net supply. With spilling, a total surplus is allowed and only the shortfalls matter.

## Verification

Run `lake build Studies.CurtailedStorage` in `proofs/` with the [pinned Lean environment](../../proofs/). Values are real numbers.

- [ResearchLab.CurtailedStorage](../../proofs/ResearchLab/Economics/CurtailedStorage.lean) · `necessary` and `automatic` prove the two directions and `repeats_iff` joins them.
- [Studies.CurtailedStorage](../../proofs/Studies/CurtailedStorage.lean) · `firm_load_iff` states the test for hourly supply and constant load. `inside_day` and `overnight` prove the example.

To compute the smallest store when total supply is sufficient, run through the cycle twice with $r\leftarrow\max(0,\,r+q-g_t)$ from $r=0$ and take the largest $r$. The second pass catches runs that cross the boundary. This shortcut follows from the test, but Lean does not check it. The [six-turbine test](hours.md#reproduce-the-storage-bound) checks the shortcut against interval sums and all reachable charges in small examples.
