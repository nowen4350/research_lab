# The smaller plant can gain more without overtaking the larger one

[Fixed capacity](capital.md) · [Trade evidence](../export-entry/breadth.md) · [Proof](../../proofs/Studies/Expansion.lean) · [Numerical model](capital.py)

Two plants get the same software discount and the same opportunity to expand. **By day one the larger plant gains four units and the smaller gains none. By day two the smaller gains six and the larger five.** The larger plant can still match everything the smaller one can do.

This is a constructed counterexample about attainable quantities. A bigger gain, a higher final level and a larger gain in income are three different claims. The [payment study](income.md) addresses the third.

## One extra day

Ten configurations are ready at the start. Each plant has ten compatible kits and 100 money units. Each accepted unit costs 10. The software charge falls from 60 per positive run to zero. The small plant has three acceptance slots on day one and the large plant eight. Neither has regular slots on day two. A project ordered at the outset can add seven slots on **day two only** at a cost of 10. Both sites have access to it on identical terms.

| Deadline | Small, fee 60 | Small, fee 0 | Gain | Large, fee 60 | Large, fee 0 | Gain |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Day one | 3 | 3 | 0 | 4 | 8 | 4 |
| Day two | 3 | 9 | 6 | 4 | 9 | 5 |

With the old fee, paying another 10 leaves 30 for production. The small plant can already complete three without the project. The large one would give up the fourth. At the new price the project leaves 90, enough to complete nine at either site. The gains differ because the starting levels differ.

These are four separate planning problems at each deadline. The higher output available on day two does not repair an order already missed on day one. We do not add the rows or let a manager see future surprises.

## Solve for the project price

Keep the project size fixed and vary its charge $I$ over nonnegative integer ticks. The price range for the reversal is narrow.

| Project charge | Day-two gain at small site | Day-two gain at large site | Larger gain |
| --- | ---: | ---: | --- |
| 0 | 6 | 6 | Tie |
| 1–10 | 6 | 5 | Small |
| 11–20 | 5 | 4 | Small |
| 21–30 | 4 | 4 | Tie |
| 31 or more | At most 3 | 4 | Large |

Giving both plants free expansion makes the small plant's **baseline** rise too. That is why the reversal requires a positive charge. With a fixed option price the effect of the software cut must be computed against the best plan **at each price**, including the possibility of buying the project before the discount.

## A reusable test

Let $D(a,c,T)$ be maximum acceptances under dated arrivals $a$ and expiring slots $c$ from the [deadline result](capital.md#the-deadline-test). Let $K$ be available kits, $B$ the budget, $F$ the software fee and $p$ the unit charge. For $p>0$ the exact maximum is

$$Q(c,F) = \min\left\{K,D(a,c,T),\left\lfloor\frac{\max(0,B-F)}p\right\rfloor\right\}.$$

At $p=0$ use the physical ceiling when setup is affordable and zero otherwise. Declining both purchases is feasible. With a one-time project that adds the dated slots $e$ the exact maximum becomes

$$\max\{Q(c,F), Q(c+e,F+I)\}.$$

If the original line cannot reach a positive target $q$, first check that $K$ and $D(a,c+e,T)$ each reach $q$ and that $F+pq\le B$. Then the target is feasible exactly when **$I\le B-F-pq$**. Even a free project cannot substitute for qualification by the deadline. If one site offers at least as many slots on each day as another, with identical other inputs, it can reproduce every feasible schedule both with and without the project. This ordering of levels gives no corresponding guarantee for the changes in two maxima.

## Evidence for a real comparison

The [power study](../data-centers/power-gate.md) distinguishes ordering equipment, receiving it and putting it to work. [Aïd et al., abstract](https://arxiv.org/abs/1406.0055) analyze irreversible investment with construction time under uncertain demand. We borrow the distinction between committing and having access to capacity. Our example has one optional project, a known qualification date, enough jobs and a fixed cash budget. It assigns no demand process, equilibrium, discount rate, resale value, depreciation or optimal investment policy to firms.

For a matched comparison obtain the **offer** for each feasible expansion, its validity window, qualification date, staffing, cost and what the investment displaces. Seek records for rejected offers as well as installations. Record the old terms and first available date without using realized uptake to reconstruct the menu. Count only interchangeable accepted units at predeclared deadlines. A site with an exclusive supplier, financing on different terms, binding total energy or shared reviewers violates the equal-menu comparison. Longer-run accumulation and relocation remain separate questions. No national labels have been assigned to the two plants.

Local arXiv snapshot `reading-04566c8439fd6f69`, title and abstract search `"time to build" investment`, newest first, limit four, returned [1406.0055](https://arxiv.org/abs/1406.0055) and [2308.14506](https://arxiv.org/abs/2308.14506). The search omits other terminology and papers outside the collection. Neither source sets the example's parameters.

## Verification

Run `just verify-capital`. The [independent enumeration](test_capital.py) compares optional project and idle schedules in 25,920 small cases and checks project charges 0–201 for the two plants. Run `just verify-proofs` for [ResearchLab.Capital](../../proofs/ResearchLab/Economics/Expansion.lean). Its `funding_limit`, `output_exact`, `expanded_exact`, `more_slots`, `more_slots_expanded` and `project_limit` use whole units, integer money ticks and a common horizon. [Studies.Expansion](../../proofs/Studies/Expansion.lean) proves `levels`, `early`, `projects` and the **if and only if** in `reversal` for all nonnegative integer charges. See [the dependency record](../../frontier/lineage/expansion.json).
