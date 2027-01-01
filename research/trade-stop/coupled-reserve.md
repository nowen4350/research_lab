# When should a shared crew split up?

*Research Lab · 1 January 2027 · Exploratory mathematical study. The hours are synthetic.*

**Two jobs can share the same measured rates, tie under both obvious plans, and still need opposite schedules.** In this example, both working together throughout and finishing one job at a time take 768 crew-hours. The best schedule takes 741. The best plan for the opposite response takes 795.

The practical question is what to measure before committing the crew. In one specified family, measuring the rate when the partner is 25% complete cuts worst-case regret from 27 to 9 hours. A perfect inspection after both jobs reach 25% leaves 22.3125 hours of worst-case regret. Under a broader set of decreasing response curves, even one perfect advance reading anywhere can leave at least 24 hours.

[Formal example](../../proofs/Studies/CoupledReserve.lean) · [Assumption challenge](../../proofs/Studies/ReserveChallenge.lean) · [Independent calculations](coupled_reserve.py) · [Results](reserve-results.json) · [Tests](test_coupled_reserve.py) · [Evidence](reserve-readings.json)

## What could be real?

Crews can need clear roads to restore electricity. Drainage pumps can need electricity to clear the roads. [Danziger and Barabási, pp. 2–3 and Fig. 3](https://barabasi.com/media/Danziger_et_al-2022-Nature_Communications.pdf#page=3)
describe such dependencies. Their [Imelda comparison](https://barabasi.com/media/Danziger_et_al-2022-Nature_Communications.pdf#page=7)
found longer outages closer to flooded roads. They use a function relating one network's recovery to the other's state, with details that must be estimated.

This motivates the question. Their observations supply no numerical parameter here. Actual networks have locations, precedence, new damage, travel, multiple trades and priorities beyond finishing both jobs. [Cavdaroglu et al., pp. 1 and 4](https://mitchjrpi.github.io/papers/integrated.pdf#page=4)
model installation, assignment and scheduling jointly. Our two-job reduction keeps just one crew and reciprocal work rates. Every numerical result below is conditional.

## The world and the decision

A single divisible crew restores two work packages X and Y. Initially both are at zero. Both must reach one. Let x and y denote fractions complete and u the share of crew effort assigned to X. For elapsed crew-hours τ,

```text
dx/dτ = u / R(y)           dy/dτ = (1−u) / R(x)
R(z) = 256 [2 − z + s b(z)]      b(z) = z(1−z)(1−2z)
0 ≤ u ≤ 1                        −1 ≤ s ≤ 1
```

R(z) is hours per full job at fixed partner progress z. The number 256 sets a convenient unit. The two jobs share the same response. Its shape parameter s stays fixed throughout. Work can be divided continuously with no setup cost, travel, spoilage, failure or idle time. The response is positive and nonincreasing on the whole interval. More progress on the partner always helps or leaves productivity unchanged.

| Partner complete | s = +1, hours per job | s = −1, hours per job |
|---:|---:|---:|
| 0% | 512 | 512 |
| 25% | 472 | 424 |
| 50% | 384 | 384 |
| 75% | 296 | 344 |
| 100% | 256 | 256 |

The family is constructed to agree at 0%, 50% and 100%. Differences on either side of halfway cancel when both jobs advance together. The example tests what can be identified from the readings. We chose it after exploring the model and used no fitting or held-out data.

We choose a path in progress space. The crew can follow milestones as work advances. A plan cannot use elapsed time, realized speeds or informal reports to infer s unless the specified diagnostic supplies it. This is a restriction on feedback. With perfect continuous productivity data the information problem would change.

## Which path wins?

| Plan | s = +1 | s = −1 |
|---|---:|---:|
| Split equally throughout | 768 | 768 |
| Complete X before starting Y | 768 | 768 |
| Bring X alone to 75%, catch Y up to 75%, finish together | **741** | 795 |
| Split to 25%, finish X alone, then Y alone | 795 | **741** |

For s positive the first mixed plan wins. For s negative the second wins. Within each plan X and Y can be exchanged. The theorem gives a minimizer without claiming it is unique. For s = 0 every plan costs 768. The exact minimum for all s is **768 − 27 |s|**.

If the only goal were the smallest worst-case *duration*, both simple plans already guarantee 768. Better diagnostics cannot lower that ceiling because s = 0 is possible. The gains below concern *regret*, the extra time compared with knowing the response and having no inspection constraint.

## How two coupled ODEs become one number

The [filter study](filter-clock.md) certified a scalar approximation. Here a different calculation avoids solving the trajectories in clock time. Add the two budget identities to eliminate u. This gives dτ = R(y) dx + R(x) dy. The known part is 256 times the exact differential of 2(x+y) − xy. From start to finish it costs 768 hours along **every** path. The remaining signed path score W is

```text
W = ∫ b(y) dx + b(x) dy        hours = 768 + 256 s W.
```

The central theorem is that the set of possible W is exactly [−27/256, 27/256]. Thus the entire continuous scheduling problem has one scalar decision a = W / (27/256), ranging over [−1,1]. The hidden response stays outside that decision. This reduction relies on a common rate function and affine dependence on s.

**Lower bound.** Put k(z) = −z/8 up to z = 3/4, and k(z) = b(z) afterward. Let K be an antiderivative of k. For x ≤ y define

```text
V(x,y) = 2 K(x) + (y−x) k(x).
```

Swap x and y for x > y. The derivatives agree at equality. The two partial derivatives are at most b(y) and b(x) respectively. The key polynomial identity is
b(t) − b(z) − b′(z)(t−z) = (t−z)²(2t+4z−3). It certifies every tangent used here since z ≥ 3/4. With nonnegative progress, the increase of V cannot exceed the accumulated score. Its endpoint difference is −27/256. Reflection about one half bounds −W the same way.

**Attainment.** The plan that brings the jobs separately to h and finishes together has W = −h³(1−h). The plan that works together to 1−h and finishes separately has W = +h³(1−h). Moving h from 0 to 3/4 continuously realizes the entire interval, including each interior decision without a lottery. At h = 3/4 the bounds meet. The bound covers schedules with arbitrarily many finite switches and smooth changes of allocation within each leg.

**Formal scope.** [CoupledWork](../../proofs/ResearchLab/Economics/CoupledWork.lean)
defines a route as a finite concatenation of parametrized differentiable legs with nondecreasing coordinates and differentiable accumulated score. Its `complete_bound` includes crossings of the diagonal inside a leg. [WorkClock](../../proofs/ResearchLab/Economics/WorkClock.lean)
proves the score-to-time identity along the same path, constructs serial and joint legs and links the unit-clock and elapsed-time ODEs to the leg equations. [WorkResponse](../../proofs/ResearchLab/Economics/WorkResponse.lean)
proves `scores` and the optimum `minimum`, including a lower bound directly on routes charged at the actual rate. Reparametrization by accumulated time is explicit for the attaining pieces with positive speed. We claim no general existence theorem for arbitrary measurable controls, delays or state jumps.

## What to measure before work starts

Choose one test level q using an external trial before dispatch. It reports R(q) with bounded absolute error of eight hours per full job. Test setup and delay cost zero for now. No probability distribution is assumed. The hidden state and error can combine in any allowed way. The planner sees only the resulting reading. A commitment is a whole path conditional on the report. No additional party reacts. The loss of a fixed scalar action a in state s is 27 (|s| + s a) hours.

| Observation before committing | Least worst-case regret |
|---|---:|
| None, or the midpoint alone | 27 h |
| 25% or 75% | 9 h |
| Best point, about 21.13% or 78.87% | 8.76851 h |

At 25%, subtract 448 from the reading to get m = 24s + error. Use a = −m/8 clipped to [−1,1]. A large positive m chooses the serial start. A small signal gives an intermediate path. At m = 0, s = +1/3 and s = −1/3 can produce exactly the same observation. Any one path loses at least nine hours in one of them. The clipped policy matches the bound for every admissible report.

[WorkSignal](../../proofs/ResearchLab/Economics/WorkSignal.lean) proves indistinguishability and the matching rule. The sharp regret bound for b(q) > 0 and error e > 0 in normalized units is 27 min(1, e / b(q)). Here e = 8/256. For negative b(q), negate the centered reading. The best point maximizes |b(q)|. Its square is at most 1/108. The [application](../../proofs/Studies/CoupledReserve.lean) proves `best_probe` at (3−√3)/6 and the minimum 81√3/16 hours. The second point follows by reflection. A quarter test costs about 14 extra minutes of worst-case regret relative to the exact best point. Collecting it is worthwhile under this loss if its independent cost is less than 18 crew-hours compared with no test.

[Montiel Olea, Qiu and Stoye](https://arxiv.org/pdf/2312.17623#page=1)
study statistical treatment choice under partial identification. We use bounded errors and paths that realize deterministic compromises. Their Gaussian sampling and policy results are not inputs to this bound.

## What waiting for the truth costs

Now suppose s is revealed exactly, but only after the crew brings **both** jobs to the same inspection point q, with 0 ≤ q ≤ 1/4. Neither can go past it before the other arrives. The route to that point is chosen in ignorance. Any allowed continuation may depend on the exact result. The comparison is against knowing s before work starts without a required stop. This experiment charges for the forced checkpoint and the information delay together.

The least worst-case loss in hours is

```text
G(q) = 27 [1 − (1−2q)^4] − 256 q³(1−q).
```

| Required joint checkpoint | Worst-case regret |
|---:|---:|
| 0% | 0 h |
| 3.125% | 6.14 h |
| 6.25% | 11.11 h |
| 12.5% | 18.02 h |
| 25% | 22.3125 h |

At 25%, do X to the checkpoint and then Y. For positive s, do X to 62.5%, catch Y up to 62.5% and finish together. For negative s, finish X and then Y. Relative to a fully informed 741-hour plan at the two extremes, these take 763.3125 and 744 hours. The worst premium is 22.3125 hours, **13.3125 more than the noisy advance quarter test**. A differential test cost above 13.3125 hours reverses the ranking if charged to the early test.

[WorkBand](../../proofs/ResearchLab/Economics/WorkBand.lean) confines each calculation to the portion of the curve visited by a route. [WorkGate.gate_minimum](../../proofs/ResearchLab/Economics/WorkGate.lean) uses the chord on [0,q] and the tangent at (3−2q)/4 for the positive-state continuation. The same serial opening can also achieve the stated loss bound in negative states. There is no inspection duration in these numbers. With continuous feedback or permission to pass the checkpoint independently, this bound need not apply.

## How to break the guarantee

The cubic family lets one off-center reading tell us about the rest of the curve. Suppose instead that we know only that service time is positive, strictly decreasing and agrees at the three original checkpoints. Fix **any** extra deterministic test point. Choose the opposite half of the interval and let c be its center. Compare these two service curves,

```text
p(z) = ¾ max(0, ¼ − |z−c|)
R±(z) = 256 [2−z ± p(z)].
```

Both curves are continuous and strictly decreasing, with slopes between −448 and −64 hours per unit of progress wherever differentiable. Both match 512, 384 and 256 at 0%, 50% and 100%. They even match at the chosen fourth point without measurement error.

Completing one job first takes 768 hours for the plus curve. For the minus curve, advance X to c, hold it there while finishing Y, then finish X. That takes 720 hours. Any common path costs 768 + v and 768 − v respectively. Against those feasible alternatives its losses are at least v and 48 − v. One must be at least **24 hours**. [ReserveChallenge.lower_bound](../../proofs/Studies/ReserveChallenge.lean) certifies this construction. The exact optimum over the broader family remains open. Randomized probe placement and continuous learning are outside it.

An empirical test should hold out measurements on the opposite half of the curve. In the cubic family R(1/4) + R(3/4) = 768 hours. If both readings have errors of at most eight hours, a sum outside [752,784] refutes that family with this fixed scale. Passing this check is insufficient to establish the law. With other endpoints or rates, normalize first and specify fresh thresholds before collecting data.

## Numerical checks and a failure

The [solver](coupled_reserve.py) runs three independent comparisons. The [tests](test_coupled_reserve.py) also enumerate every ordering for one to five tasks per job, compare rational polynomial costs and exercise invalid inputs.

* **Integer schedules.** In a lattice with n tasks per job, advance one task on one job at a time. Dynamic programming keeps the cheapest path to each pair of counts. The seven grids from 8 to 512 tasks confirm convergence from above. At eight tasks the minimum is 741.75 hours. At 512 it is 741.00018310546875 hours. The quarter inspection regret falls from 23.25 to about 22.3127 hours. The grid restricts work to a single task at each step. This check does not assume the continuous optimum.
* **Elapsed time.** SciPy DOP853 solves the two physical-time ODEs using target events. The 391 cases combine 17 responses with 17 paths and six inspection points. Clipping the rate input at one created a kink at the final event. One case (s = 0.625, a = −0.5) missed a 10⁻⁶ hour tolerance. The maximum difference was 1.21 × 10⁻⁵ hours, about 0.044 seconds.
* **Event check.** Leaving the cubic valid to 1.04 for trial steps, while still ending work at 1, reduced the largest difference to 3.11 × 10⁻⁹ hours. Limiting the steps to six hours reduced it to 9.10 × 10⁻¹³ hours. The original tolerance is unchanged. The initial setup remains as a recorded negative control. The three setups coincide throughout the physical domain.

These calculations check the examples. The theorem quantifies over all schedules in the stated model. No claim is made about a speed advantage over conventional optimal control or the real duration of any disaster response.

## Replay

Use the first command for an offline check from Git. The second audits the Lean declarations. The third checks the three PDFs in `.local/coupled-reserve/v1/raw` and runs all three clock-time comparisons.

```sh
just verify-coupled-reserve
just verify-proofs
just verify-coupled-reserve-data .local
```

The [reading ledger](reserve-readings.json) records queries, search misses, page anchors and versions. The [result file](reserve-results.json) stores exact fractions where possible. Regenerate with `python3 research/trade-stop/coupled_reserve.py --results`. The [proof guide](../../proofs/README.md) covers dependencies.

The [coupled-reserve-v1 release](../../releases/coupled-reserve-v1.json) pins the tested tree and three PDF digests. Run `just replay coupled-reserve-v1 coupled-reserve` for the Git-only check and `just replay coupled-reserve-v1 coupled-reserve-data` with the private archive.
