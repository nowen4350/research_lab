# A Kalman filter can miss a variance limit between perfect checks

*Research Lab · 31 December 2026 · Exploratory mathematical study*

A drifting signal starts with error variance 1. The allowed maximum is 1.25.
At budget 3 a gradually strengthening sensor passes all five checks, including
one every quarter of the interval. At time 0.348 its variance exceeds
**1.2509**. Perfect arithmetic at the five checkpoints still gives the wrong
answer to the continuous question.

| Question | Smallest budget | Scope |
|---|---:|---|
| Finish at or below 1.25 | 0.38301809 | Fixed ramp, grid of 0.00000001 |
| Stay at or below 1.25 throughout | 3.03192908 | Same ramp and grid |
| Stay at or below 1.25 throughout | 0.48 exactly | Choose when to observe |

The two ramp answers differ by a factor of 7.92. Changing when we observe
saves about 84.2% of the second budget. The sensor in the third row can
switch on instantly. The first two rows keep its shape fixed. This is a
design comparison in a synthetic model. None of these numbers estimates
a saving for a particular instrument.

[Lean application](../../proofs/Studies/FilterClock.lean) · [Search and generator](filter_clock.py) · [Exact brackets](filter-results.json) · [Source record](filter-readings.json) · [Tests](test_filter_clock.py)

## What the budget buys

On one normalized time interval let a scalar bias follow Brownian motion,
with a Gaussian initial estimate of variance 1, unit process noise and
independent unit observation noise. The observation has deterministic
gain H. In stochastic notation, dX = dW and dY = H X dt + dV. The noises
and initial state are independent. The filtered error variance P obeys

```text
P' = 1 − u P²,      P(0) = 1,      u(t) = H(t)².
J  = 1/P,           J(0) = 1,      J' = u − J².
```

Use precision J because the control enters additively. P ≤ 5/4 exactly
when J ≥ 4/5. A variance limit constrains mean squared error. An individual
tracking error can still be large. We never claim a probability that every
realized trajectory stays in a band.

A unit of budget is one unit of integrated squared gain. We assume linear
cost in that quantity. It measures neither mutual information nor dollars.
We chose a smooth late ramp to force an interior test and a difficult
equation. Set u(t) = (30 B / 31) (t + t²)². Total expenditure by t is
B (10 t³ + 15 t⁴ + 6 t⁵) / 31, exactly B at time 1.
We compare B in [0,4]. One tick is 10⁻⁸. The precision and tick size are
mathematical choices, well beyond typical calibration accuracy.

The [application](../../proofs/Studies/FilterClock.lean) proves the
antiderivative and total (`cost_deriv`, `cost_total`) and connects it to the
flexible problem (`accepts_account`). [FilterFlow](../../proofs/ResearchLab/Economics/FilterFlow.lean)
proves the reciprocal equation, order and uniqueness.
[FilterExistence](../../proofs/ResearchLab/Economics/FilterExistence.lean)
extends the field to a bounded Lipschitz one, applies Picard–Lindelöf and
proves that the extension agrees with the original along the path. Indeed
0 ≤ u ≤ 16 implies 1/(1+t) ≤ J(t) ≤ 4. Each price in the design interval
has a solution. Uniqueness concerns the interval alone.

## What can be solved in closed form

The fixed ramp gives a test where one should not expect a familiar formula.
Write J = y′/y with y(0) = y′(0) = 1. Then y″ = λ t²(1+t)² y, with
λ = 30 B/31. For B > 0 put α = λ^(1/6), s = αt, h(s) = y(s/α).
Direct differentiation gives

```text
h″(s) = s²(s + α)² h(s).
```

The coefficient is a monic quartic and exactly the square of a monic
quadratic. In [Acosta-Humánez, Blázquez-Sanz and Venegas-Gómez,
Lemma 2.1 and Theorem 2.2, p. 5](https://arxiv.org/pdf/1908.07666#page=5),
the remainder on completing the square is therefore zero. A necessary
condition for Liouvillian solutions is that one of ±b₁ − 2 be a nonnegative
even integer. Here both equal −2. A Liouvillian J would make
exp(∫J) a nonzero Liouvillian solution, a contradiction. The same holds
for P by reciprocation. The argument permits convergent series and special
functions. At B = 0 we have the elementary solution P = 1 + t.

This exclusion uses a published theorem and a written reduction. The Lean
results stand independently of it. We make no priority claim for the ODE,
the comparison method or verified integration.

## How one calculation controls all times

The two stages have different jobs. Python searches for a price and a
polynomial. Lean checks that **any** polynomial passing the stated tests
bounds the true solution, then checks the proposed integers. The search
procedure can change without changing the mathematical guarantee.

1. Start p with constant and linear coefficients both 10²¹. With n = 30 k
   and d = 31 × 10⁸ at tick k, choose each next coefficient by rounding
   down the coefficient of degree i in n(t + t²)²p divided by
   d(i+1)(i+2). Missing coefficients count as zero.
2. Form e = n(t+t²)²p − d p″, including the high powers left over when
   p stops. Check every coefficient is nonnegative and 10¹² e(1) ≤ d p(0).
   The five witnesses need degree 34 or 49.
3. Set r = p′/p. Its derivative equals u − r² − e/(dp).
   Since p ≥ p(0) > 0 throughout, the last term is between 0 and 10⁻¹².
   Scalar comparison gives r(t) ≤ J(t) ≤ r(t) + 10⁻¹² t, hence the
   uniform bound r(t) + 10⁻¹² used by the code. The proof compares
   derivatives at a possible crossing. No independence, discretization
   or statistical coverage assumption enters.
4. For the continuous pass, check c = 0.3467799915285. The accepted ramp
   satisfies 0.64 ≤ u(c) ≤ 0.64 + δ with δ = 10⁻¹² and J(c) > 0.8 + δ.
   After c the vector field at the floor points up. Before c, any recovery
   above the floor has slope at most δ. There is less than one time unit
   to recover. An earlier breach would contradict the certified value at c.

[FilterSeries.enclose](../../proofs/ResearchLab/Economics/FilterSeries.lean)
and [FilterRamp.certified and one_check](../../proofs/ResearchLab/Economics/FilterRamp.lean)
formalize these steps. Integer polynomial identities and rational point
comparisons reduce in the Lean kernel. No floating answer is an axiom.
The one-check argument depends on a nondecreasing rate. It does not transfer
unchanged to a signal that turns off twice.

## How close were the calls?

The last failing ramp and the first passing ramp straddle the limit by much
less than the precision of a typical plot. Rows show outward-rounded
variance intervals at the indicated time, computed from the integer witnesses.

| Budget | Time | Lower | Upper |
|---:|---:|---:|---:|
| 0.38301808 | 1 | 1.250000010730 | 1.250000010732 |
| 0.38301809 | 1 | 1.249999998873 | 1.249999998876 |
| 3.03192907 | c | 1.250000000250 | 1.250000000252 |
| 3.03192908 | c | 1.249999999954 | 1.249999999957 |

At B = 3 the five values at times 0, ¼, ½, ¾ and 1 round to 1, 1.22038,
1.16000, 0.73960 and 0.40650. At 0.348 the interval is
[1.250950007620, 1.250950007622]. The [numeric file](filter-results.json)
stores the fractions as integer fields or decimal strings. Decimal display
intervals are computed by Python. Lean proves the decisions, including
the strict inequality at 0.348 (`hidden_miss`), and the two cutoffs for
every one of the 400,000,001 grid budgets (`budgets`). The event is
monotone in B (`ordered` and `larger`). The last failure and first success
also bracket the continuous infimum. A rounded grid optimum is a different
claim from an exact real root.

## The cheapest clock

For a more flexible sensor let C(t) be cumulative spend. Assume it is
continuous, starts at zero and never decreases. Require positive J with
J(0) = 1 and (J − C)′ = −J². This includes a switch in rate and permits
more general continuous spending curves. The physical model only needs
ordinary, piecewise continuous rates.

With no measurements, J falls to 4/5 at time 1/4. For any admissible
schedule, J − C cannot rise above 1/(1+t), since its slope is at most
the slope of the free curve whenever they meet. At 1/4 it is at most 4/5.
Over the last three quarters a safe path has (J − C)′ ≤ −16/25. To finish
at J ≥ 4/5 requires C(1) ≥ (3/4)(16/25) = **12/25**.

Equality is attainable. Wait until 1/4, then use u = 16/25, or gain H = 4/5,
until the end. Variance stays exactly at 1.25 after the switch.
[FilterSchedule.minimum and attains](../../proofs/ResearchLab/Economics/FilterSchedule.lean)
prove the general formula (1−a)/(1+a)² when the required precision is
1/(1+a) for any a in [0,1]. The application proves `flexible` as an
attained minimum. The `FilterSchedule.timing` lemma also explains the
competing incentives. If two schedules have equal total cost and one
has already spent at least as much at every time, its final precision
can only be lower or equal. Delayed sensing can help at the finish even
while allowing an earlier breach.

## Evidence and limits

[Kalman and Bucy, 1961, equation IV, p. 100](https://eceweb1.rutgers.edu/~gajic/pdffiles/519KalmanFiltering/KalmanBucy1961.pdf#page=6)
give the finite-time covariance equation. We set F = 0, G = Q = R = 1.
[Tanaka et al., equations 1–4, p. 2](https://arxiv.org/pdf/2202.02880#page=2)
show the related gain-control setup. Their stability condition on A excludes
our zero drift, and their objective combines error and mutual information.
We use their work for context only. The [source record](filter-readings.json)
preserves searches, misses, PDF digests and page checks. The stochastic
derivation and any fit to a real sensor remain outside the formal proof.

This follows the [inventory study](stock-fit.md) by reusing its
[comparison argument](../../proofs/ResearchLab/Economics/Stock.lean).
The new step is finding tight decisions from a bounded error without an
elementary solution. A numerical solver with proper event detection finds
the same answer. The five-check failure comes from what was checked.
We have no evidence of a speed advantage over a specialized solver.

The pilot used DOP853, a scalar peak search and root finding before the
integer proof. The independent replay integrates P directly. The exact
search bisects both budget intervals, with 31 probes each including endpoint
checks. For 505 times and budgets the largest observed absolute difference
between DOP853 and p/p′ was 1.37 × 10⁻¹¹, below the exploratory 10⁻⁹
replay tolerance. That tolerance has no role in the proofs.

A useful next test would measure the fastest allowed gain change and noise
drift on a real device. Impose a slew limit on H, pay for activation and
repeat the optimization on held-out runs. A finite slew limit rules out the
attaining step as written. Correlated noise, delayed observations or a hidden
second state would also require revisiting the covariance equation. A
scalar comparison theorem alone cannot justify a matrix-valued filter.

## Replay

Run from the repository root. The first command uses only Git and the
locked environment. The second runs the Lean audit including dependencies.
The third checks the three PDFs under `.local/filter-clock/v1/raw` and
the independent SciPy calculation. Details are in the [Lean guide](../../proofs/README.md).

```sh
just verify-filter-clock
just verify-proofs
just verify-filter-clock-data .local
```

To inspect the generated proof fragment or reproduce the decimal report,
run the generator with `--lean` or `--results`. The ordinary check compares
both with the committed versions. Tests independently convolve coefficients,
check signs and rounding, integrate the covariance by RK4, and reject a
changed inequality or an unresolved margin.

As an additional negative control, we copied the Lean application to a
temporary file and changed `Below quarter 87 250 3997 5000` to
`Above quarter 87 250 3997 5000`. The integer test in `quarter_checked`
proved that altered statement false. This checks the proof independently
of the Python test that rejects a mismatched source fragment.

The [filter-clock-v1 release](../../releases/filter-clock-v1.json) fixes
the tested source tree and the input digests. Use
`just replay filter-clock-v1 filter-clock` for the Git-only check and
`just replay filter-clock-v1 filter-clock-data` with the private archive.
The cached proof check requires the pinned Lean and Mathlib packages.
