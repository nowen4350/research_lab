# When does a reserve actually cover two orders?

[Study guide](README.md) · [Physical evidence](physical.md) · [Shared mathematics](../../proofs/ResearchLab/Economics/SharedReserve.lean) · [Applications](../../proofs/Studies/SupplyReview.lean) · [Input checks](../../proofs/CheckSupplyReview.lean)

## One reserve

Suppose the buyer needs to cover residual shortfalls of `a` and `b` interchangeable units of two different specifications by a common deadline. Deduct committed deliveries first. Up to `k` newly reserved units can pass both specifications. Dedicated supply for either specification is unrestricted. The objective counts units with equal costs. All amounts are nonnegative integers. Feeding the model with observed qualified spare capacity requires evidence that is missing in the current graph.

- If only **one** call can arrive, the minimum reserve is `a + b − min(k,a,b)`.
- If **both** can arrive together, the minimum is `a + b`. A flexible unit must be assigned to just one call.
- The difference is exactly the flexibility credit a buyer would overstate by ignoring the possibility of a joint call.

The lower bound in the first case follows by adding the two requirements and deducting at most the shared coverage that helps both. Reserve that much flexible supply, then dedicate the residuals. In the second case add the two demands and assign dedicated stock. One extra flexible qualification saves a unit in the first case exactly while both residuals exceed the existing flexibility limit.

In `ResearchLab.SharedReserve`, `either_iff`, `both_iff`, `next_unit` and `false_cover` give the minima, marginal saving and exact interval in which only the first plan works. In `Studies.SupplyReview`, `example_budget` uses fictional gaps of 70 and 50 units with 30 dual-qualified. The two minima are 90 and 120. [Exhaustive enumeration](test_graph_rules.py) checks all 216 triples up to five.

A shared subcontractor does **not** supply a value for `k`. A contract for both primes might buy unrelated products. Even two identical parts could be fully committed. To use the result, establish common eligibility, preexisting reservations and independent calls, and check unit costs. If qualifying a flexible unit costs more or shortages can be deferred, change the optimization.

## What import mass can force

Adapt the [existing allocation interval](../../proofs/ResearchLab/Economics/Exposure.lean). One order of size `q` must fit wholly in one of two forms. In the first form the nominated origin and all others can supply `a,b` units. In the second they can supply `c,d`. All units in these pools are assumed available. Reject infeasible orders before asking whether a given origin is necessary.

`zero_possible` says an origin-free assignment exists exactly through `max(b,d)`. By `forced`, a feasible order requires that origin exactly when

```text
max(b,d) < q ≤ max(a+b,c+d)
```

For the two [ferroniobium lines](physical.md#ferroniobium), treat every imported kilogram in the chosen line as acceptable and uncommitted. Temporarily exclude domestic production, stocks, exports and future trade. `ferro_interval` gives a strict lower bound of 2,648,155 kg and an inclusive upper bound of 9,606,624 kg. The first quantity is all non-Brazilian mass on the second line.

`ceiling_kg` converts the five-year solicitation estimate up to 584,265 whole kg using the exact pound conversion. `ferro_ambiguity` constructs both zero and complete Brazilian allocation at that illustrative size. This compares magnitudes across unequal periods. It is deliberately disconnected from any schedule. The order origin fields give separate evidence. If only the first line qualifies, an invoice proves a source, or the second pool is already committed, the two-form exercise cannot establish the available choice.

## Assays

Mass fractions use integer parts per million. The hypotheses use the cited clauses as written, without measurement error, rounding or any additional acceptance rule.

- **Ferroniobium.** [The three maxima](physical.md#ferroniobium) are 200 ppm phosphorus, 200 sulfur and 4,000 silicon. Under those maxima, failing the strict tariff condition requires equality on all three (`boundary`). A tuple of 199, 201 and 4,000 passes the strict disjunction and fails a maximum (`different_tests`). Neither test covers the rest of the specification.
- **Electrolytic manganese.** Use [Table 2 and its footnote](physical.md#manganese). At the four contaminant ceilings of 400, 500, 50 and 2,050 ppm, the calculated grade is 997,000 ppm. With no unlisted mass and oxygen of 4,000 or 1,000 ppm, the actual fractions are 993,000 and 996,000 ppm. Both meet the illustrated tender inequalities. In that closed balance `mass_threshold` characterizes the 995,000 ppm minimum exactly and `two_samples` proves the two examples. Real laboratory certificates and tariff treatment remain separate evidence.

[Replay](README.md#replay) checks the archived pages, paired trade values, application inputs and theorem dependencies. A change in the product definition, unit, grade limits or substitution rule calls for a new application. These theorems supply no probability that a shortage will occur.
