# Certifying an inventory target from an incomplete supply network

Research Lab · Methods paper 1 · Version 1.0 · 29 December 2026

## Abstract

Can a factory certify tomorrow's stock when its supplier has never delivered to that site? We construct a two-supplier, two-site example in which six observations leave four regression coefficients unidentified but determine the missing delivery rate under additivity. We derive the exact range of that rate among near-minimizers of squared error. We then enclose the continuous solution of a nonlinear inventory equation using two rational functions. Every fit within the chosen tolerance clears a terminal requirement of 0.761 stock units. At the lowest admissible rate the certified margin exceeds 0.000003 units, although an eight-step Runge–Kutta calculation predicts a miss. An unmeasured interaction of just −0.00001 rate units reverses the decision without changing any observation. Lean checks the fit bound, trajectory inequalities and reversal. The result identifies the next measurement to seek in this constructed case. An empirical guarantee would require evidence on that interaction and on the operating law.

## The decision

A factory has an empty buffer. Its release policy sends material to production faster as inventory rises. A manager wants to promise at least 0.761 units remaining at the end of one period. Two suppliers, A and B, have delivered to two sites, X and Y. The manager needs the rate for B at Y. This is the only missing pairing.

| Pair | First rate | Second rate | Mean |
| --- | ---: | ---: | ---: |
| A at X | 0.99 | 1.01 | 1.00 |
| A at Y | 0.97 | 0.99 | 0.98 |
| B at X | 1.01 | 1.03 | 1.02 |
| B at Y | Unobserved | Unobserved | Unknown |

**Table 1.** Constructed measurements in stock units per period. One stock unit is the amount used to normalize inventory. All six measurements have equal weight. We chose the numbers, precision and deadline to make a close decision visible. No firm was sampled. The two repeats provide no estimate of future reliability.

Two questions matter. Could a better fit or a finer simulation change the answer? Could a new measurement change it even if the calculations are perfect? The first concerns the accuracy of the calculation. The second concerns what the observations identify.

Our [earlier decision study](policy-proof.md) bounded the payoff of every admissible plan without expanding the price tree. Here we take the same approach across two models. The regression hands an interval to the differential equation. The output is a statement about every rate in that interval and a witness to failure outside it.

## What the matrix identifies

Let θ = (a, b, x, y) give one effect per supplier and site. A rate is the sum of its two effects. The three distinct rows of the design matrix are (1,0,1,0), (1,0,0,1) and (0,1,1,0), each observed twice. Let S denote the sum of the six squared residuals.

Adding any constant to both supplier effects and subtracting it from both site effects leaves all six predictions unchanged. The matrix has rank three. Yet the missing row (0,1,0,1) equals the second row plus the third minus the first. Consequently **every least-squares solution predicts 0.98 + 1.02 − 1.00 = 1.00** for B at Y. Computing four separate effects is unnecessary for this question.

This is classical estimability. The contrast has a representation using observed rows [1]. Related fixed-effect models make identification depend on the network of observations [2]. Here deleting the A–X measurements breaks the connection. Raising A and lowering Y by the same amount then preserves the two remaining means while changing B–Y. This is a negative control for the claim that three distinct pairings are enough in this design.

### An exact price for changing the prediction

Write r, s and t for fitted values minus the three observed means in Table 1 order. Let d = b + y − 1. Then d = −r + s + t. Expanding the paired residuals about their means gives

**S = 0.0006 + 2(r² + s² + t²).**

The smallest loss is 0.0006. Cauchy–Schwarz gives **S − 0.0006 ≥ 2d²/3**. Equality holds for (r, s, t) = (−d/3, d/3, d/3). Choose any value for a, then fit x, y and b in that order. The bound is attained for every d.

It follows that an excess-loss budget Δ permits exactly the missing rates in **1 ± √(3Δ/2)**. With Δ = 1/1,500,000, the range is 0.999 to 1.001. Δ is an allowance in squared rate units. It carries no confidence level. No sampling law, independence assumption or asymptotic approximation enters this calculation.

This shortcut is specific to the design. A general linear solver recovered the same projection. We measured agreement and sensitivity. We have no evidence of a runtime advantage over a numerical library.

## From a fitted rate to a trajectory

Use normalized time 0 ≤ t ≤ 1. Let q(t) be inventory and u(t) the arrival rate. Specify the release rule and initial state by

**q′(t) = u(t) − q(t)²,     q(0) = 0.**

The coefficient on q² is one in the chosen units. This is an operating rule for a buffer that rations withdrawals at low stock. It omits lead times, discrete lots, capacity limits and production that stops when a component is missing. The criterion concerns terminal inventory alone. A factory could keep inventory high by starving production under a different rule.

The link between the models needs a separate premise. In the main calculation the fitted missing rate persists for the period. More generally, the proof covers any differentiable nonnegative inventory path obeying this equation when the rate stays in the band at every instant. A period average alone cannot establish that assumption.

### A local check for a whole interval

Suppose a lower candidate L starts at zero and satisfies L′ + L² ≤ a. An upper candidate U starts at zero and satisfies U′ + U² ≥ b. If a ≤ u(t) ≤ b and all three paths are nonnegative, then **L(t) ≤ q(t) ≤ U(t)** throughout the interval.

For the lower bound, whenever L ≥ q we have L′ − q′ ≤ q² − L² ≤ 0. Compare L − q to the line εt for any ε > 0. At a contact the former has smaller derivative, so it cannot cross above that line. Let ε decrease to zero. The upper argument exchanges the roles. This extra comparison avoids assuming strict separation at a tangent contact. Related barrier methods use differential inequalities to certify reachable states [3].

We choose candidates from the continued fraction for the hyperbolic tangent [4]. At constant positive rate c, the exact solution is √c tanh(√c t). The closed form supplies an independent check and a witness that a trajectory exists. The proof of the bounds only needs differentiation and signs.

Put z = ct². The fifth and sixth convergents, in descending order of their values, are

**U(c,t) = ct(945 + 105z + z²) / (945 + 420z + 15z²)**

**L(c,t) = ct(10395 + 1260z + 21z²) / (10395 + 4725z + 210z² + z³).**

Call the positive denominators D₅ and D₆. Direct differentiation gives two residuals with opposite signs.

| Candidate | Derivative plus squared stock minus c | Role |
| --- | --- | --- |
| U | c⁶t¹⁰ / D₅² | Upper bound at the high rate |
| L | −c⁷t¹² / D₆² | Lower bound at the low rate |

**Table 2.** The signs hold at every real time in the window. Checking a finite set of time points would leave the intervals between them open.

At a common rate the exact gap U − L is c⁶t¹¹/(D₅D₆). At c = 1 the gap is at most 1/9,000,000 over the entire period. The two denominators are at least 945 and 10395. This bound measures mathematical approximation error. The interval from uncertainty in c is much wider.

## Results

**Conditional result.** Every admissible fit carried forward as a constant rate leaves more than 0.761003 and less than 0.762185 units at the deadline. The same inequalities hold under arbitrary within-band variation for paths satisfying the stated law. The requirement of 0.761 is therefore met. This is a universal statement within the model.

| Constant rate | Certified lower | Certified upper | Exact formula, rounded | Decision |
| ---: | ---: | ---: | ---: | --- |
| 0.99899 | 0.760997338 | 0.760997386 | 0.760997339 | Miss |
| 0.99900 | 0.761003248 | 0.761003296 | 0.761003249 | Clear |
| 1.00000 | 0.761594155 | 0.761594203 | 0.761594156 | Clear |
| 1.00100 | 0.762184817 | 0.762184865 | 0.762184818 | Clear |

**Table 3.** Terminal stock. Bounds are rounded outward to nine decimals. The first row is the adverse case outside the maintained rate interval. The other rows are its lower endpoint, center and upper endpoint.

### A calculation can give the wrong decision

At the lowest admitted rate, the fourth convergent only establishes a lower bound of 0.760998518 rounded to nine decimals. With a fifth-order upper bound above the target, that pair is inconclusive. Replacing the lower bound by the sixth convergent settles the decision. Two time-stepping methods show why the distinction matters.

| Method | Stock at rate 0.999 | Stock at rate 0.99899 |
| --- | ---: | ---: |
| Forward Euler, 256 steps | 0.761714978 | 0.761709060 |
| Classical Runge–Kutta, 8 steps | 0.760999661 | 0.760993751 |
| Classical Runge–Kutta, 32 steps | 0.761003236 | 0.760997326 |
| Certified decision | Clear | Miss |

**Table 4.** The coarse Runge–Kutta calculation rejects both promises. Even 256 forward Euler steps accept both. With 32 Runge–Kutta steps both point decisions agree with the proof. These selected comparisons illustrate threshold sensitivity. They do not compare equal computational budgets or optimized integrators. The [full results](stock-fit.json) retain both schemes at 4, 8, 16, 32, 64 and 256 steps for all four rates.

For constant inflow, the limiting rate is bracketed by **0.99899442**, which fails, and **0.99899451**, which succeeds. We found the endpoints by separate searches and checked the two rational inequalities directly. Ordering the trajectories extends each conclusion outward. An initial attempt to decide adjacent points on a grid spaced by 0.0000001 left 0.9989945 unresolved by these two bounds. The narrower grid locates two certified endpoints. We make no decision inside the remaining gap using that pair of bounds.

### Two failures with identical terminal stock

First relax the allowed error in the predicted rate by 1%, from 0.001 to 0.00101. The required excess-loss budget rises by 2.01% because the cost is quadratic. The equality case in the regression now permits a rate of 0.99899. Its trajectory provably misses the target.

Next keep the original loss budget. Give B at Y a separate interaction effect of −0.00001 on top of the lowest admissible additive fit. This produces the same failing rate while leaving every observation and its fitted value untouched. The first failure asks how well we insist on fitting the measurements. The second asks why a particular unobserved pairing should obey that fit at all.

Even a strict least-squares minimizer cannot rule out an unrestricted interaction. At the exact fit center, an effect of −0.00101 suffices. The smaller −0.00001 counterexample specifically uses the adverse end of the original tolerance interval.

## What a factory would have to measure

A repeat on any observed pair can refine a mean. It cannot identify an effect unique to B at Y. A matched delivery trial on that route can address the missing term. The margin from 0.999 to the certified success rate is only 0.00000549. Table 1 reports inputs to hundredths. If those entries were rounded, replace the two A–Y rates by 0.96899 and 0.98899. Both still round to the displayed values. Their mean falls by 0.00101, the within-pair differences stay fixed and the best additive fit now predicts 0.99899. The same printed table then supports opposite decisions at the exact minimum loss.

Before relying on the result, measure B–Y receipts, withdrawals, stock and timing together. Fix the requirement and the tolerance before inspecting outcomes. Hide other known pairings in a larger panel, compute route-specific intervals and count false assurances, missed opportunities and unresolved decisions. Preserve periods with no shipment. A supplier unable to qualify a batch can be absent from successful delivery records. A field study would also need to test whether actual withdrawals follow the proposed release rule.

The contribution here is an auditable example connecting a fit criterion, a continuous trajectory and a decision reversal. The method builds on verified integration [5] and the separation of mathematical search from proof [6]. A verified numerical integrator may be preferable for a more complicated equation. The particular rational functions used here exploit the form of this law. We have no algorithm that finds a short certificate for every differential equation, nor a test of whether an AI agent is faster at discovering one.

Experiments with plasma control [7] illustrate the additional work between a simulated trajectory and physical operation. Research on earthquake propagation through Japanese supply chains [8] shows how observable links can be challenged using a placebo network. Neither field study calibrates our stock law.

## Reproducibility

The [general Lean module](../../proofs/ResearchLab/Economics/Stock.lean) proves `ResearchLab.Stock.compare_paths`, `ordered` and `exists_constant`. The [application](../../proofs/Studies/StockFit.lean) uses namespace `Studies.StockFit`.

| Statement | Lean declarations or separate check |
| --- | --- |
| Fit optimum and sharp prediction band | `least`, `sharp_loss`, `attained`, `rate_band` |
| Signed residuals and ordering | `low_derivative`, `high_derivative`, `sandwich` |
| Width and robust decision | `gap`, `nominal_precision`, `safe`, `fitted_stock` |
| Explicit failures | `below_target`, `miss`, `interaction` |
| Numerical comparisons and grid endpoints | [Exact fractions and numerical baselines](stock_fit.py), [independent checks](test_stock_fit.py) |

Run `just verify-stock-fit` from Git first. The [release](../../releases/stock-fit-v1.json) pins the public code and eight background sources. `just replay stock-fit-v1 stock-fit-data` checks the private archive and independently fits the matrix with NumPy. `just verify-proofs` runs Lean and the axiom audit with the [pinned packages](../../proofs/README.md#run-the-checks). The illustrative rational numbers are in the theorem statements or definitions. Python computes the finer grid endpoints, comparison tables and rank check separately. Lean makes no claims about floating-point implementation accuracy.

### Scope and review

Internal full paper, version 1.0. AI agents wrote the analysis and code and ran the checks above. No independent peer review or external validation has taken place. We selected the example and thresholds exploratorily, including the two near-boundary rates. The controls include removal of a network edge, a weaker approximation, two numerical baselines and an unobserved interaction. The [dependency record](../../frontier/lineage/stock-fit.json) separates physical assumptions from the mathematical claims. Reopen the operational conclusion if the additive model or within-period transfer fails. The fit identity and the comparison theorem survive those objections on their stated domains.

### Search and sources

On 29 December 2026 we searched PubMed and arXiv locally, using abstracts, newest first, at most five records per query and no date or availability filter. The [search log](stock-search.json) records both snapshots, the 24 exploratory queries, 68 distinct returned identifiers and five empty searches. The search began broadly with games and verification, then narrowed to graph regression and differential inequalities. We supplemented it with targeted searches of article titles, publisher sites and technical references. The selected examples inform methods and reporting. This purposive search cannot establish priority or completeness.

The [source ledger](stock-readings.json) identifies editions, locations, hashes and 20 checked passages. The lab received no observations from these sources for Table 1.

1. SAS Institute. [Estimable functions](https://support.sas.com/documentation/cdl/en/statug/66859/HTML/default/statug_intromod_sect042.htm). SAS/STAT 13.1, introduction to linear models. Row-space criterion.
2. Jochmans K, Weidner M. [Fixed-effect regressions on network data](https://arxiv.org/pdf/1608.01532#page=8). 2019, version 4, pp. 4 and 8. Connectivity and normalization.
3. Sogokon A, Ghorbal K, Tan YK, Platzer A. [Vector barrier certificates and comparison systems](https://logic.kastel.kit.edu/ap/pub/vector-barrier.pdf#page=6). Formal Methods, 2018, pp. 418–437. Scalar comparison and its extensions.
4. NIST. [Digital Library of Mathematical Functions, equation 4.39.1](https://dlmf.nist.gov/4.39). Hyperbolic tangent continued fraction. The signs used here are verified directly.
5. Immler F. [A verified ODE solver and the Lorenz attractor](https://link.springer.com/content/pdf/10.1007/s10817-017-9448-y.pdf#page=1). Journal of Automated Reasoning 61, 2018, pp. 73–111. Verified numerical enclosures.
6. Davies A et al. [Advancing mathematics by guiding human intuition with AI](https://www.nature.com/articles/s41586-021-04086-x.pdf#page=3). Nature 600, 2021. A conjecture tested against constructed counterexamples.
7. Degrave J et al. [Magnetic control of tokamak plasmas through deep reinforcement learning](https://www.nature.com/articles/s41586-021-04301-9.pdf#page=4). Nature 602, 2022. Simulation and physical control experiments.
8. Carvalho VM, Nirei M, Saito YU, Tahbaz-Salehi A. [Supply chain disruptions. Evidence from the Great East Japan Earthquake](https://www.kellogg.northwestern.edu/faculty/alirezat/JapanEQ.pdf#page=28). Quarterly Journal of Economics 136, 2021. Placebo production network, PDF pp. 28–29.
