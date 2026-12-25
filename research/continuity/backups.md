# How much service does another supplier buy?

A second seller who can deliver only when the first one already meets demand adds no coverage. Two sellers with a common indispensable input may improve throughput up to the shared limit. Two suppliers of complementary parts may accomplish nothing individually and deliver a complete unit together. Each case has a different decision rule.

[Observed purchasing](procurement.md) · [Common processing and foreign feed](antimony.md) · [Shipbuilding](programs.md) · [Delay and buffers](conflict.md#what-the-united-states-and-partners-can-measure)

## Work backwards from accepted service

[Workstream](../../proofs/ResearchLab/Economics/Workstream.lean) describes a production tree for one agreed window. A leaf is available **qualified** capacity, net of prior commitments. A pair of necessary services contributes the smaller quantity. Interchangeable services with separate budgets add. A recipe consuming `k` positive units per complete output contributes the whole-number quotient by `k`. The recursive definition of delivery requires a feasible integer allocation, including the split across substitutes.

- `feasible` proves that demand fits exactly when it is no greater than this recursively computed capacity. `attained` proves the bound attainable and `improve` proves monotonicity. `robust` tests every joint realization in a rectangular set at the simultaneous lower corner. This allows reallocation after the realization. No probability or independence assumption is needed. If the lower corner is impossible the test remains sufficient and can be too pessimistic.
- `inverse` follows a single adjustable branch backwards. Subtract inventory without going below zero, multiply by the recipe, and stop if a fixed complementary limit fails. `exhausted` proves that failure here really means no increase in this branch alone suffices. `increment` gives the exact extra amount after crediting current supply.
- [Backups.common, qualification and missing](../../proofs/Studies/Backups.lean) illustrate the two checks. With two suppliers of capacities `a,b` and shared conversion `u`, target `d` is possible precisely when `a+b ≥ d` and `u ≥ d`. If `u < d` no amount added only to `b` suffices. If a different process needs three inputs per unit, already has `a` inputs and can finish at most `u` units, the missing inputs are `max(0,3d−a)` provided `d ≤ u`.

**Check the tree.** A common resource must enter once. Repeating its name on two leaves would double-count what either buyer can draw. Cross-branch sharing that cannot be represented by one common limit needs explicit allocation constraints. Changes of recipe, stock across periods, lead times spilling into the next window and correlated qualifications must be resolved before entering capacities. The theory cannot infer them from a buyer list.

## Total cover across service periods

Let a case be a day or a specified scenario. Give each case a whole-unit need and each available supplier a deliverable quantity. Credit the lesser of need and combined supply in that case. Sum these credits across the fixed cases. For alternative scenarios this sum is a coverage score. It has no automatic expected-value interpretation.

[Standby](../../proofs/ResearchLab/Economics/Standby.lean) proves the following facts for this model.

1. `more`, `increase` and `diminishing`. A new supplier adds the lesser of remaining need and its own deliverable amount in each case. Its incremental gain can only fall as other suppliers are added. Shocks can affect many suppliers together. Within a case, additions cannot drain one another's budgets.
2. `extra` and `certificate`. If every candidate in a comparison set adds at most `m` to the current selection, any portfolio of at most `k` of those candidates scores at most the current score plus `k m`.
3. `contracts` and `geometric`. With equal slots, always taking a largest available gain contracts the gap to each fixed comparison set of size at most `k`. After `n` additions the residual gap is at most `((k−1)/k)^n` times its initial value for positive `k`. Keep every comparator available at each step. This is the classical greedy guarantee specialized to capped supplies. See [Nemhauser, Wolsey and Fisher (1978), section 4](https://thibaut.horel.org/submodularity/papers/nemhauser1978.pdf#page=13). The proof has no numerical optimizer or optimality oracle in it.
4. `shortfall` and `exact_service`. If the sum misses total need by at most `s`, each individual deficit is at most `s`. Total credit equals total need exactly when **every** window is covered. A good percentage on a large total can coexist with a whole missed window.

### Where the guarantee stops

[Backups](../../proofs/Studies/Backups.lean) checks all these examples directly. Their capacities are synthetic, with no calibration to any firm.

| Result | Interpretation |
| --- | --- |
| `timing` | Two sellers each cover one day. Together they cover one or two depending on the overlap. |
| `two_slots` and `tight` | Two greedy choices give at least 75% of the best two choices on total cover. Four unit needs laid out in a square, two row options and a diagonal attain the bound. Pick the diagonal in a first-place tie and either row serves only one new need. The two rows serve all four. |
| `complements` | With one kit requiring both parts each alone gives zero. The second addition now increases in value. The preceding guarantee cannot be assumed. See also [Bian et al. on conditions beyond submodularity](https://arxiv.org/pdf/1703.02100#page=1). |
| `blind_spot` | Across two periods one option gives `(n+2,0)` and another `(n,1)`. Total service prefers the first even though for positive `n` only the second maintains service in both. |
| `worst` and `arbitrarily_poor` | Now maximize minimum service. With two slots and `n` units needed in each period, the options give `(n,0)`, `(0,n)` or `(1,1)`. The last wins the first greedy step. No next addition raises the minimum above one. Together the two specialists deliver `n` in each. The ratio can be arbitrarily poor. |

For a continuous load, specify minimum usable output in each required period and test that constraint first. For a flexible workload test deadline, storage and restart losses separately. An energy sum, an annual nameplate or an average utilization figure cannot supply the missing service profile. A field check needs hours of accepted delivery under joint stress and timed substitution trials. A purchase plan alone is insufficient.
