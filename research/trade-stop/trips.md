# How much capacity can a buyer count on?

*Research Lab, 29 December 2026. A synthetic methods study.*

A carrier can deliver 49,091 units for 79,431 credits in 139 trips. Let it spend six more credits and it can legally use 207 trips. An optimizer actually returned the second plan. Out of 496 shared trips, that leaves 289. A later customer who needs 300 would be eleven short. The later customer is hypothetical.

**The first decision is who picks the plan.** A buyer with dispatch rights can keep 357 trips free at either price. A buyer with only a price ceiling can guarantee 300 remaining trips precisely when the ceiling is between 79,431 and 79,436 inclusive. Put a hard limit of 196 first-order trips in the contract to secure the second order directly. This guarantee assumes that the fleet and its slots are otherwise usable.

We first wrote the [problem in Lean](../../proofs/ResearchLab/Economics/TripSpec.lean) and [fixed the test](trips-protocol.md). An AI assistant then wrote two programs and proofs that they solve the problem for every permitted input. Each program takes the quantities and prices and finds a plan. Neither receives a proposed answer from another optimizer. The second program also settles the buyer's guarantee. We compared both programs to conventional solvers. The cost of writing a proof and the cost of running it answer different questions.

## The specification

Let X and Y carry *a* and *b* units per trip and cost *u* and *v* credits, all positive integers. Relabel vehicles so *av ≤ bu*, making Y at least as economical per unit. Either can be larger. Minimize *ux + vy* over nonnegative integer counts subject to

```text
ax + by ≥ D       demand
  x + y ≤ T       total trips
      x ≤ X       available X trips
      y ≤ Y       available Y trips
```

The type `Planner` requires a program to return either a feasible plan with a bill no higher than every feasible bill, or a proof that every plan fails. Any minimizer qualifies. The specification requires no search algorithm.

To see the effect of indivisible loads, take capacities 7 and 4, prices 9 and 5 and five trips available. At 26 units, two X and three Y trips cost 33. At 27 units, four X trips cost 36. Ordering one more unit frees a trip. At 36 units delivery is impossible. [Studies.TripSearch.switch and reserved](../../proofs/Studies/TripSearch.lean) also test the assumption of interchangeable cargo. Require one Y trip at 27 and the cheapest bill rises to 37. The model omits delays, congestion, disposal charges and multiple products.

## Two exact solutions

**First, how far must we search?** For a fixed X count the cheapest completion uses the minimum Y count, the positive part of the remaining demand divided by *b* and rounded up. Start at the smallest X count the fleet can support. If *p* X trips can be replaced by *q* Y trips at no higher price and with at least as much capacity, only the first *p* consecutive X counts need consideration. Refill to the minimum after moving down. Adding all *q* trips literally might breach a cap. The proof checks the refill against both limits.

The inequalities are *a/b ≤ q/p ≤ u/v*. The smallest positive denominator in this interval is exactly the shortest prefix that always works for this menu. To see necessity, take a proposed shorter width *w* and demand *aw* with enough Y trips to start at zero. Matching the all-X bill using fewer X trips would exhibit a valid exchange of size at most *w*. That contradicts minimality. For 7, 4, 9 and 5 the width is four. At price 10 for X it drops to one.

The [exchange proof](../../proofs/ResearchLab/Economics/TripSearch.lean) gives `window` and `sharp`. [TripFraction](../../proofs/ResearchLab/Economics/TripFraction.lean) finds the denominator by jumping between adjacent fractions and proves `uniform`. [TripPlanner.solve](../../proofs/ResearchLab/Economics/TripPlanner.lean) runs the bounded scan. Names in the reusable library are under `ResearchLab.Trips`.

**Second, why check consecutive counts?** Over the interval in which Y may be needed, count backwards from the largest usable X count. Up to a constant the bill has the form

```text
U i + V floor((a i + k) / b),     0 ≤ i ≤ n.
```

Whole multiples in the slope and offset can be removed exactly. Now the quotient rises by at most one. Between two increases the cost is linear, so only one end of each group matters. The transition points satisfy a quotient problem of the same form with a smaller divisor. One recursive call finds the best transition. Compare it with the outer endpoint and check the all-X boundary separately.

[FloorMinimum.minimize](../../proofs/ResearchLab/Economics/FloorMinimum.lean) accepts signed weights. Its `cheaper` and `logarithmic` lemmas prove that a recursion allowance of at most twice the integer base-two logarithm of *b*, plus one, suffices. This bounds recursive steps. Large-integer operations still cost time. [Blocks.solve](../../proofs/ResearchLab/Economics/TripBlocks.lean) proves the same original contract, including empty and clipped intervals.

A constructed [stress order](../../proofs/Studies/TripBlocks.lean) has *bu − av = 1* and *b ≤ v*. The lemma `unit_gap` forces the uniform prefix width to equal *b*, here 2,353,412,818,241,252,672,952,597,492,098. The order starts at zero and leaves the whole width available. The compiled second program returned *b − 1* X trips and 17 Y trips. A separate exchange proof `stress_plan` establishes optimality, and `stress_budget` bounds the recursion allowance by 201. We did not time a scan of that width. The lower bound concerns a particular scan strategy.

## The second order

The buyer chooses a ceiling first. The carrier then observes the entire order and may dispatch **any** plan below or at the ceiling. The buyer sees the spare capacity after dispatch. No probability is assigned to the carrier's choice. The columns report the smallest and largest possible remainder. Intermediate remainders may be impossible.

| Allowed bill | Guaranteed spare trips | Best spare trips |
|---:|---:|---:|
| 79,430 | Infeasible | Infeasible |
| 79,431–79,433 | 357 | 357 |
| 79,434–79,436 | 323 | 357 |
| 79,437–79,443 | 289 | 357 |
| 79,444 | 289 | 365 |

The order uses X with capacity 377 and price 610, Y with capacity 233 and price 377, and all caps equal to 496. The three affordable plans at 79,437 are (116, 23), (61, 112) and (6, 201). They cost 79,431, 79,434 and 79,437. The 68 extra trips cost six credits, about 0.00755% of the minimum. A budget of 79,444 allows (129, 2) and saves eight more trips if the buyer controls dispatch.

**The two questions require different constraints.** To save at least *s* slots, lower the trip cap to *T − s* and ask the minimum-bill planner. To see if a carrier can use at least *r* slots, require *r ≤ T* and restrict X by the two conditions below, where *K* is the ceiling.

```text
r ≤ x + Y
ux + vr ≤ K + vx
```

These bounds ensure there is room and money to extend an affordable plan with enough Y trips to reach *r* if needed. Conversely every plan already using *r* or more satisfies both bounds. The second inequality can impose either a lower or an upper limit on X depending on the two prices. Prepay the mandatory X trips and solve for the rest. Both tests become monotone yes-or-no questions even though achievable trip counts have gaps. Binary search finds both endpoints.

[Range.solve](../../proofs/ResearchLab/Economics/TripRange.lean) proves each endpoint is attained and every allowed plan lies between them, or reports that the budget buys no plan. In [Studies.TripReserve](../../proofs/Studies/TripReserve.lean), `reserve_300` and `improvement` prove the two thresholds for every whole-number ceiling. The first attempt to prove those statements with a general arithmetic tactic stalled. Lean could decide the two necessary boundary cases through the new affordability tests.

**No universal percentage fixes this problem.** For capacities 4 and 7, take prices *4k + 3* and *7k + 5*, demand 28 and seven slots. Four Y trips are uniquely cheapest at *28k + 20*. Seven X trips cost one more and leave zero spare slots. For every positive integer *r* one can choose *k* so this difference is less than 1/*r* of the minimum. Theorems `guarantee` and `arbitrarily_small` prove the loss of assurance. They make no prediction that a carrier will use all seven trips.

**Can the program find the price without a guess?** The follow-up [TripQuote](../../proofs/Studies/TripQuote.lean) starts with a required reserve. It finds the minimum affordable price and asks whether every affordable plan protects the reserve. Below the minimum there is no feasible contract. From that minimum onward, a failure persists at every higher ceiling because the offending plan still qualifies. A binary search finds the last safe integer. If every plan is safe, there is no upper limit. If the cheapest price already admits an unsafe plan, no ceiling works.

The general theorem `Studies.TripQuote.exact_window` covers all price ceilings and both empty cases, including an impossible first order. The example above needs no proposed price. With the order and a reserve of 300, `TripQuote.find` returns 79,431 through 79,436. For a reserve of 358 it returns no interval. The second result holds even though a buyer controlling dispatch can retain 365 trips. The carrier could always choose the cheaper 139-trip plan. This companion follows the original release. It is checked by the current `just verify-proofs` and changes no locked outputs.

## A Boolean test

The budget question can be written as a list of clauses. A Boolean variable Xᵢ means there are at least *i* X trips. Force X₀ true, X at the cap plus one false, and each higher threshold to imply the one below. Do the same for Y.

For each X count *i*, include two clauses. Either X exceeds *i* or Y covers the remaining demand. Either X is below *i* or Y stays below the first count that would breach the budget or joint cap. Clamp thresholds to the sentinel range. Every clause has at most two distinct literals. This is a structured 2-SAT family.

[TripSAT.equivalent](../../proofs/ResearchLab/Economics/TripSAT.lean) proves both directions, including decoding arbitrary Boolean assignments. `SAT.solve` uses the original numeric inputs to construct an assignment or prove that none exists. `SAT.inspect` takes an explicit formula and the generating numbers, checks the entire ordered list, then uses the same proof. It returns unknown for any other list. Reordering clauses can cause rejection. Neither is a solver for general SAT.

The numeric representation is much smaller. At width 10,946 the six instances have 87,696 clauses each. The two representations have equivalent answers but very different reading costs. The measured Lean programs need the menu and order even on the clause path. Their proof begins at the typed representation. Text parsing, the external compiler and the timing equipment remain outside that proof.

## Independent checks

The [specification and protocol](trips-protocol.md) were committed in `76edc4c`. [Input and first prediction digests](trips-lock.json) followed in `09c9db3` before scoring. Development included the small worked order. These are arithmetic checks, with no blind test of automated discovery. The second planner, price game, public examples and SAT comparisons are exploratory.

| First planner | Orders | Feasible | Impossible | Width one | 95th percentile width | Maximum |
|---|---:|---:|---:|---:|---:|---:|
| All small inputs | 229,376 | 73,184 | 156,192 | 193,536 | 2 | 4 |
| Larger generated inputs | 4,096 | 4,087 | 9 | 2,850 | 5 | 81 |

The [independent checks](trips.py) tried both counts on the small grid and swept the first count on the large orders. They also tried every denominator up to the first valid one. All 233,472 feasibility, bill and width checks passed. The second program returned a different tied plan on 1,285 small and three larger inputs. Agreement in objective alone can hide different use of a fleet.

- [Budget test](trips_range.py). Exhaustive pair enumeration agreed on 232,425 budget and order combinations. Of the 59,850 affordable cases, 26,781 had different endpoints. The grid rotates budgets and the additional cases deliberately test price thresholds. These frequencies have no commercial interpretation.
- [Signed quotients](trips_contest.py). The [Lean wrapper](../../proofs/Studies/TripContest.lean) negates the two coefficients and replaces the exclusive upper limit by its predecessor. The same algorithm matched all 28 public [yukicoder 3397](https://yukicoder.me/problems/no/3397) answers, ten with a billion choices, and 4,096 generated signed examples checked by enumeration. The format and examples were seen before testing. No hidden judge submission.
- [Boolean checks](trips_sat.py). All 66 decisions matched an independent sweep and two SAT libraries. We checked every returned satisfying assignment. All 66 changed formulas with a contradictory added clause got an unknown response from the Lean inspector. [Tiny tests](test_trips.py) compared the entire set of satisfying assignments against the legal plans across 11,760 assignment trials. Counts across these experiments overlap.

## Measured costs

All times below are exploratory on a single Ryzen 7 4700U core, Linux, Lean 4.33.1, GCC 16.2.1, Python 3.14.10, OR-Tools 9.15.6755, HiGHS 1.16.1 and PySAT 1.9.dev28. Seven shuffled batches after warmup. Each cell is median elapsed microseconds per decision or order. Parsed inputs are already in memory. Repeat counts are chosen in a pilot to stabilize short measurements. These are within-host repeats. They measure neither independent orders nor uncertainty about future systems.

**Minimum bill**. The first group uses the first 64 large generated orders. Each other row uses three demands near a difficult pair of consecutive Fibonacci rates. Each width is the proven uniform search length for its menu.

| Group | Lean prefix | Lean quotient | C++ quotient | C++ scan | CP-SAT | HiGHS default | HiGHS zero gap |
|---|---:|---:|---:|---:|---:|---:|---:|
| Varied | 0.247 | 1.11 | 0.337 | 32.6 | 2,078 | 6,615 | 6,631 |
| 233 | 18.1 | 2.14 | 0.815 | 8.27 | 4,129 | 12,387 | 12,907 |
| 1,597 | 118 | 2.77 | 1.09 | 53.6 | 5,175 | 46,298 | 65,694 |
| 10,946 | 808 | 3.40 | 1.37 | 378 | 2,559 | 19,152 | limit |
| 75,025 | 5,503 | 4.70 | 1.66 | 2,483 | 55,525 | 19,609 | limit |

[Full timing and status counts](trips-results.json) include the 0.5-second soft limits, initialization and seven batch durations. The [C++ control](trips_native.cpp) uses bounded signed integers and overflow traps. The Lean quotient method uses arbitrary-precision arithmetic. The prefix wins the varied group. C++ ran the quotient method faster than Lean on all five groups.

[CP-SAT](https://developers.google.com/optimization/cp/cp_solver) built a fresh model per request. HiGHS updated an existing integer model. The Python calls include modeling and retrieval. CP-SAT returned exact answers on all 76 cases. Across the seven repeats, default HiGHS returned a feasible higher bill on nine distinct cases each time, with relative differences inside its [0.01% gap tolerance](https://ergo-code.github.io/HiGHS/dev/options/definitions/#mip_rel_gap). This is consistent with the stopping rule. The zero-gap setting recovered the exact plan at 79,431 and reached the time limit on all six orders in the two widest groups. Timeouts establish no optimum.

A clean build of the first executable cost 7.98 seconds, of which 5.33 were Lean library checking and C generation. The second took 12.07 seconds, of which 8.95 were library work. Both builds include the width diagnostic. A fresh process on the first varied request took about 5.9 milliseconds per compiled Lean program with warm caches. The Python harness loads both solver libraries at startup, so its fresh-process readings are harness costs only. Proof development, search for the method and failed attempts are excluded from timing. We did not measure the total cost of solving a new problem once.

**A budget decision on the same Boolean instance**. The [SAT records](trips-sat.json) contain all six timing modes. Kissat 4.0.4 uses a [direct C loop](trips_kissat.c) linked to the [PySAT](https://pysathq.github.io/docs/html/api/solvers.html) build. Full timing starts with integer literal pairs in memory and includes solver allocation, adding clauses, solving and release. Lean inspection starts with its parsed list and checks every clause against a regenerated list. All timing paths return a decision. Model extraction and independent validation are outside the clock.

| Group | Instances | SAT | Lean from order | Lean with inspection | Kissat full C | Kissat solve call only |
|---|---:|---:|---:|---:|---:|---:|
| Small | 48 | 20 | 0.551 | 16.2 | 17.5 | 0.732 |
| 233 | 6 | 3 | 1.89 | 446 | 280 | 1.19 |
| 1,597 | 6 | 3 | 2.37 | 3,306 | 1,751 | 5.68 |
| 10,946 | 6 | 3 | 2.86 | 26,393 | 12,606 | 38.3 |

The [Kissat solve call](https://raw.githubusercontent.com/arminbiere/kissat/master/src/kissat.h) excludes loading and work already done while accepting clauses. It can be very short. Lean wins from the original numbers against fresh solver construction. With an explicit formula and a direct C comparison, Kissat wins the three larger groups. In the first pilot Python overhead made the inspector look better. Another pilot let input cleanup contaminate the compact timing. The final driver drops unused clauses before the timer and keeps the measured inputs live through its end.

## Earlier work

Hirschberg and Wong studied the [two-variable integer knapsack problem](https://ics.uci.edu/~dhirschb/pubs/p147-hirschberg.pdf#page=2) in 1976. Their Section 2 discusses minimal denominators. [FLINT's continued fraction notes](https://flintlib.org/doc/algorithms/number-theory/continued-fractions.html) cover the simplest fraction in an interval. [Mizar's 2025 explanation](https://zenn.dev/mizar/articles/ce055db5234c17) treats the signed floor problem. We found the contest after building the quotient routine. The [literature log](trips-readings.json) records eight prior local abstract queries, identifiers and missing coverage. The local index alone missed these sources.

The [earlier auction](sealed.md) showed how one structure can simplify a payment calculation. Here the same typed problem supports two distinct solution methods and a second decision about spare capacity. No algorithmic priority, general speed advantage or estimate of an LLM's discovery rate follows. An informative next test would give an agent unseen problem families with a fixed development budget and score total time to verified solutions against an expert using the same libraries. A third vehicle type, dispatch windows and a required grade mix would each force a new proof.

## Reproduction

Run `just verify-trips` from Git to check digests, the reported medians, example thresholds, synthetic test populations and small independent comparisons. With the pinned Lean toolchain and [two timing records](trips-inputs.json) and [eight archived sources](trips-readings.json), run `just verify-trips-data .local`. [The replay](trips_report.py) compiles from source, regenerates the locked predictions, checks independent minima, rebuilds the reserve and transfer experiments, and verifies recorded solver responses. The SAT step needs the pinned PySAT build exposing Kissat symbols, a C compiler and the two fresh clause controls. The [pinned release](../../releases/trips-v1.json) recipe is `just replay trips-v1 trips-data`. Run `just verify-proofs` for the library audit.

To collect new timings outside the archived results, use a free core on a comparable Linux host. The [budget experiment](trips_sat.py) and [minimum-bill experiment](trips_bench.py) use separate inputs. The [startup script](trips_start.py) needs both binaries built in the first directory. The drivers are [orders](trips_driver.lean.in), [Boolean decisions](trips_sat.lean.in) and [signed quotients](trips_contest.lean.in).

```bash
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
taskset -c 3 uv run --offline --no-project --with highspy==1.16.1 --with numpy==2.6.0 --with ortools==9.15.6755 python research/trade-stop/trips_bench.py "$work"
taskset -c 3 uv run --offline --no-project --with highspy==1.16.1 --with numpy==2.6.0 --with ortools==9.15.6755 python research/trade-stop/trips_start.py "$work"
taskset -c 3 uv run --offline --no-project --with python-sat==1.9.dev28 python research/trade-stop/trips_sat.py --time "$work/new-sat.json"
```

Timing samples change with load. Require exact answers and consistent arithmetic on the archived readings. No software installation, remote call or solver is needed to read the results.
