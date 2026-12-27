# Can we borrow information before allocating a reserve?

> **27 December 2026 update.** The [country-code correction](../material-pressure/correction.md#what-moved-at-a-fixed-rule) replaces these numbers. At 10% the conflict flag costs six covered drops. The original release follows for replay.

**Yes, in this retrospective exercise.** Across 1,132 cases with fewer than five local examples, borrowing from peers reduced mean squared probability error from 0.229 to 0.180. At a fixed allocation budget the central model covered 137 recorded drops, versus 117.15 using local history alone. Adding a conflict flag to that central model moved 87 units of coverage and reached 11 fewer recorded drops.

[Underlying country panel](warnings.md#can-prior-conflict-predict-lost-production) · [Estimator and LP](pooled_reserve.py) · [Full results](pooled_reserve.json) · [Tests](test_pooled_reserve.py)

## Estimate first, allocate second

Use the [earlier BGS and UCDP panel](annual_mines.py) of 14 mine products. A decision concerns a national output series after two positive years. Predict a fall of at least 20% from the previous year. Fit on known 1991–2014 outcomes, then hold the fit fixed for 2015–24. There are 4,555 decisions, 25 missing outcomes and 760 known drops. The series use historical revisions. Prior results were known before this follow-up, so it is exploratory.

Partition by product table and whether the previous year also saw a drop. Optionally split again by prior internal conflict in the country of production. Within each group:

- **Local** uses the country's own earlier outcomes with one success and one failure added. **Pooled** uses the corresponding cross-country table with the same smoothing.
- **Partial** computes p from all *other* countries in that group with that smoothing. For the local probability use a Beta prior with parameters wp and w(1−p). With y local drops among n known outcomes, the posterior mean is (y + wp)/(n + w). The central weight of ten and alternatives two and forty are judgments. The prior mean is itself estimated. We do not propagate its sampling error.
- The sparse subset is defined once using fewer than five local observations in the group without a conflict split, then held fixed for all models. A series can have a long history but little experience immediately after a drop.

Each year allocate divisible hypothetical insurance up to a budget of floor(10% of eligible series). Every case has the same maximum coverage of one and the same cost. Maximize the sum of posterior means times coverage. Linear expected payoff requires only those means, even with correlated outcomes. Tail losses, correlated defaults or actual tonnes at risk would require another objective. Missing outcomes remain eligible and never influence allocation. Split ties equally. One unit covering half of two drops earns one point.

The LP fills the highest probabilities first. For any nonnegative cutoff price p, expected points are bounded above by p times the budget plus the sum of positive probability excesses over p. The [code](pooled_reserve.py) verifies equality in rational arithmetic at the last funded probability. This is also a clearing rule for equal-cost coverage. The scores are forecasts, not supplier bids.

## What transferred

Mean squared errors use 4,530 known outcomes. Lower is better. Coverage counts are points reaching observed drops, out of 452 allocated. They measure a selection exercise, not losses prevented.

| Model | All cases | Sparse | 10% coverage on drops |
| --- | ---: | ---: | ---: |
| Local | 0.14967 | 0.22891 | 117.15 |
| Pooled | 0.13749 | 0.18138 | 119.05 |
| Partial, w = 2 | 0.13793 | 0.18754 | 138 |
| Partial, w = 10 | 0.13430 | 0.17973 | 137 |
| Partial, w = 40 | 0.13523 | 0.18148 | 120 |
| Partial, w = 10, with conflict | 0.13516 | 0.18053 | 126 |

Weight ten has the best probability score among these choices. Weight two catches one more drop at this budget. The difference is too small to choose a weight on the same data. In the sparse subset the improvement over the pooled model is also small.

For weight ten the conflict split changes coverage by −7, −11 and −1 points at budgets of 5%, 10% and 20%. Assign each missing outcome whichever label most favors or disfavors the split, with eligibility and allocations fixed. The corresponding ranges are [−8, −6], [−15, −9] and [−3, +1]. With weight forty at 10%, the range is [−1.17, +1.83]. Different sample definitions, dependence between years and countries, and changing conflict reporting could alter the result. This is not a causal estimate or a test of drone use. The [older broad conflict split](warnings.md#can-prior-conflict-predict-lost-production) used different groups.

## From cheaper machines to conflict costs

The lab has [participation and service models](conflict.md), [mineral forecasts](warnings.md) and [robot stock and recycling scenarios](../production-graph/robotics.md#fleet-and-materials). There is no fitted link from drone prices to conflict onset or duration. [ACLED's 2025 review](https://acleddata.com/report/whats-driving-conflict-today-review-global-trends) counts 469 non-state armed groups using drones in attacks over five years. The category includes groups other than insurgents. The count measures adoption among recorded actors. It supplies neither a price elasticity nor the denominator of potential entrants. [The UN monitoring evidence](conflict.md#what-an-invention-changes) includes damage to civilian services and delayed repair work.

Three distinctions matter for a future test.

1. **Entry and continuation.** Lower equipment prices may reduce one private cost. They need not reduce training, logistics, financing, replacement or political costs. Measure first adoption among existing actors separately from new conflict onset, intensity and duration. Separate actors who pay from civilians and public agencies bearing repair and service losses.
2. **Spending and mass.** In a homogeneous equipment class, purchases equal the net fleet change plus permanent retirements, adjusting for transfers. An illustrative 50% price decrease and 60% increase in units give 20% lower spending. With 20% less material per unit, finished material still rises 28%. These numbers are hypothetical. Apply separate service lives and material intensities by class, including civilian robots. Count repairs and spares separately from full replacements. Convert to primary material after yields, scrap, recovered stock and delays.
3. **Supply and demand can move together.** More replacements and delayed civil repairs can coincide with lower mine output. To test this, link dated price and delivery records, operating stocks, retirements, recovery, civilian outages and mineral production. Estimate common shocks jointly. Feed scenarios into a shared allocation model such as the [cooling LP](../trade-stop/redirect.md), retaining material, stage and deadline constraints. Do not apply the national conflict coefficient to individual mines.

Before forecasting, hold out countries and future years. Compare a model with equipment prices against prior participation, income, governance and commodity prices. Check reporting changes and placebo leads. Failure to improve calibration or the budget decision is grounds to reject transfer. The [resource question](../../frontier/questions.md#capacity-resources) stays open.

## Replay

Run `just verify-pooled-reserve` for the synthetic tests. Run `just verify-pooled-reserve-data` for 79 files from [continuity-v1](../../releases/continuity-v1.json) under `.local/continuity/v1/` and the [ACLED context page](pooling-inputs.json) under `.local/continuity/pooling/`. The latter is a source check only. It never enters the forecasts.

Local abstract searches used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, no year filter and five-result limit. Queries `"drones" "armed groups"`, `"drones" "conflict" costs` and `"Bayesian" "mineral production"` returned zero, two and two hits. None supplied a usable conflict-price estimate.
