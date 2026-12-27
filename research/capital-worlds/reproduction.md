# If making capital were free

**Suppose an AI can produce any program immediately, correctly and for free. What else can that program make?** A free design with one paid execution per new machine can sustain a long boom and then slow abruptly. A machine that can reproduce its own execution supply can keep growing. Giving its best production methods to a trading partner can erase the benefit of international specialization even while both countries produce more on their own.

These are comparisons between possible worlds. No rate below is an estimate for a country or a calendar year.

| Change one premise | What changes in the example |
|---|---|
| The external service required for each new machine falls by 99.9% | The first ten doublings become indistinguishable from completely free service. In round 20 the stock is only 1.05% as large. |
| A planner can produce two machines per invested unit in place of 1.2 | With the specified preferences, consumption **falls 18.2% today** and rises 11.6% in the next period. |
| [Two specialists](specialists.md) cut design work by 99.9%, keeping their physical differences | Six rounds of exchange raise productive capacity by 57.2% over isolation, up from 15.8%. Sharing the best physical methods takes this premium to zero. |
| [Each specialist insists on surviving a cutoff](exit.md) | The same reduction can open trade for short waits and close it for longer ones. Credible delivery of goods already underway matters separately from normal shipping capacity. |

## Name the scarce input

In a model with a single capital stock, the price of a machine often disappears when one unit of foregone output buys one machine. Changing that conversion factor can matter even when today's production function is unchanged. [Acemoglu’s lecture on endogenous growth](https://economics.mit.edu/sites/default/files/inline-files/Lecture%208%20-%20Neoclassical%20Endogenous%20Growth_1.pdf#page=22) distinguishes consumption and investment goods. [Von Neumann’s expanding economy](https://competitionandappropriation.econ.ucla.edu/wp-content/uploads/sites/95/2017/08/VonNeumannGrowthFixedPoint.pdf#page=2) allows circular production with more processes than goods. The [earlier replication example](../productive-capacity/autonomy.md) changed the supply of complete kits. Here a kit may itself make components for other kits.

* A **one-time design** is a fixed cost. Once supplied, all firms can use it in this experiment. Removing that cost can change entry and the first working date without changing the rate at which an incumbent copies its plant.
* **Per-machine customization** uses time on every build. This can change the long-run reproduction rate, comparative advantage and investment demand. The [exchange calculation](specialists.md) charges the same real resource as production for this step.
* **Execution** can require an outside service for each addition, a service for every running unit each day, or one shared update for a whole fleet. These imply different quantity limits. The service example below bills only new builds. An ongoing service charge of p per active unit with supply one immediately limits active units to 1/p. Offline machines may still exist.
* **Capital literally free in every respect** is an unbounded production technology if it delivers positive useful output at arbitrary scale with no time, space, input or demand bound. Any finite plan can add another copy. A useful finite model has to say where scaling stops. If a copy takes a round of an existing machine, that machine's time already has an opportunity cost.

### A check that stacks

Take any finite list of activities, each with a vector of required capacities and new outputs. Pick nonnegative accounting weights. If every activity's weighted output is at most g times its weighted requirements, the same holds for every nonnegative mixture. If fraction s of existing stock survives, consumption and outside deliveries occur at period end, and activities together use at most current stocks, then

```text
V(t+1) + C(t) ≤ (s+g) V(t) + E(t).
V(T) + Σ (s+g)^(T−1−t) C(t) ≤ (s+g)^T V(0) + Σ (s+g)^(T−1−t) E(t).
```

The sums cover t = 0,…,T−1. V, C and E use the same weights. Inputs may be locations, skills, generations, equipment or in-transit goods by remaining delivery time. A capacity that wears differently can be represented by an explicit carry activity with common s = 0. A budget for an exhaustible input has to be carried too. Any valid weights give an upper bound. An actual plan attaining it proves sharpness. Comparing welfare requires an additional choice model.

This lets a local change invalidate a large conclusion in a precise way. A newly available method with output above its allowance breaks this particular certificate. That alone does not show whether the activity can run, which other input will bind or how much production will rise. Zero-weighted inputs yielding positive-weighted output fail every finite g **for those weights**. A certificate with zero weight on the outcome says nothing about it. [QuantEcon’s treatment](https://python.quantecon.org/von_neumann_model.html) shows how operating intensities and dual prices arise in linear activity analysis. No market-clearing or strategic assumptions are needed for this inequality.

[Reproduction.lean](../../proofs/ResearchLab/Economics/Reproduction.lean) proves aggregation in `total` and `menu`, the one-period and cumulative inequalities in `period` and `budget`, equality in `sharp`, and the zero-input obstruction in `free`. Theorems `linear` and `finite` give limits with fixed additions. Theorem `kit` sums labor requirements before inversion. Theorem `dual` covers even signed matrix entries with feasible nonnegative quantities and row weights.

## Cheap and free can look identical

Start with one self-maintaining machine. Each can make one more per period. Every addition needs p units of an outside service. One unit of that service is available each period. At p = 0 the service constraint is absent. At p > 0 take every opportunity to build.

```text
K(0) = 1
K(t+1) = K(t) + min(K(t), 1/p)
```

| Service per addition | Round 5 | 10 | 11 | 20 | 40 |
|---|---:|---:|---:|---:|---:|
| 1 | 6 | 11 | 12 | 21 | 41 |
| 0.001 | 32 | 1,024 | 2,024 | 11,024 | 31,024 |
| 0 | 32 | 1,024 | 2,048 | 1,048,576 | 1,099,511,627,776 |

**The order of the limits changes the answer.** Divide stock by the completely free path 2^t. At any fixed t, the ratio equals one for all sufficiently small positive p. With any fixed positive p, it tends to zero as t grows because stock is at most 1 + t/p. If some capacity is lost each period, fixed additions can even impose a finite ceiling. Observing ten perfect doublings would tell us p ≤ 1/512 under these rules. It cannot distinguish p = 0 from p = 0.001.

If suppliers themselves expand at rate a, make a^t outside services available at price one. For 1 ≤ a ≤ 2, stock equals 1 + Σ a^j over j = 0,…,t−1. At a = 1.5, round 20 now has 6,649.5 machines. At a ≥ 2 the path doubles indefinitely. Even highly capable robots can grow only as fast as their slowest indispensable service unless they can substitute away from it or expand it too.

[Recurring.lean](../../proofs/ResearchLab/Economics/Recurring.lean) proves the finite coincidence, sign and linear bound in `early`, `zero`, `positive` and `at_most`, both limits in `cheap_first` and `long_first`, and the expanding-supply cases in `geometric` and `unconstrained`. This is a stress test for fixed dependence. A one-time license or a reusable service shared across all additions violates the billing premise.

## Why consumption can fall

Choose whether to consume a unit's service now or devote the unit to making capital. With stock K, service c and next stock K′, assume 0 < c ≤ K and K′ + gc ≤ (s+g)K. Here g is output in new complete units per invested unit. It is a production rate in this separate model. Capital cannot be liquidated to consume more than one service per unit today.

Adopt log utility for this calculation only. At each nonterminal date put weight 1−d on log service and d on the continuation. At the terminal date value log stock. Require 0 < d < 1, s ≥ 0, g > 0 and positive stocks. This is a deliberately narrow choice rule following the structure of [optimal growth problems](https://dynamics.quantecon.org/optgrowth.html). Repeated substitution gives terminal weight d^T. One can maximize at every horizon with

```text
c/K = min(1, (1−d)(s+g)/g)
K′/K = max(s, d(s+g)).
```

The continuation's coefficient on log stock is one. Increasing the productivity of investment while holding service productivity fixed makes giving up a unit of service more rewarding. In the interior, increasing g shrinks the consumption fraction whenever s > 0. The first period's lower service can be optimal even though the old plan remains feasible.

| Starting at K = 1, s = 1, d = ½ | First service | Stock after one | Second service |
|---|---:|---:|---:|
| g = 1.2 | 11/12 | 11/10 | 121/120 |
| g = 2 | 3/4 | 3/2 | 9/8 |

Here the horizon includes at least two service periods. If the new technology also delivers more than 11/9 times as much useful service per unit now, the sign of the immediate service comparison flips. A constant proportional service multiplier adds a choice-independent term to log utility. With d = ¼ both technologies devote everything to current service. With a last consumption date and no value for future capacity the final decision changes too. No choice here represents aggregate household preferences in either country.

[Saving.lean](../../proofs/ResearchLab/Economics/Saving.lean) gives the interior and no-investment solutions in `interior` and `no_new`. The logarithm inequality `log_line` supports the constrained one-step bound `unit_bound`. Theorems `optimal` and `attained` compare the policy to every feasible finite path and prove equality for the proposed policy. [GrowthCases.lean](../../proofs/Studies/GrowthCases.lean) checks the stock and service examples in `copies` and `services`.

## Which competing explanations to test

The [search ledger](reproduction-evidence.json) records 54 local queries and their limits. Thirty-one returned no records in either collection. The literature is unevenly represented. Primary texts and public teaching materials fill gaps. Preprints and model calculations supply alternatives to test, with no fitted prior over them.

| Alternative | Implication for this exercise |
|---|---|
| [Trammell and Korinek](https://philiptrammell.com/static/egtai_new.pdf#page=1) discuss automating work so machines can replicate. [The Industrial Explosion](https://www.forethought.org/research/the-industrial-explosion.pdf#page=3) labels its own doubling analysis a rough research note. | Observe whether actual additions expand every essential input. Keep doubling periods free of calendar units until an entire replication loop has been observed. |
| [The innovation-network model](https://thomas-houlden.com/assets/DHHK_May2026.pdf#page=1) focuses on combined feedback and diminishing returns. [Jones and Tonetti](https://web.stanford.edu/~chadj/JonesTonetti_Automation.pdf#page=1) emphasize tasks left to workers. [Counterarguments to scalable AI labor](https://arxiv.org/pdf/2309.11690#page=1) include regulation and production constraints. | Measure time to expand each necessary complement and test whether alternatives can bypass it. A permanently fixed outside flow is a strong premise. |
| [External sales versus recursive use](https://www.ecb.europa.eu/press/conferences/shared/pdf/20261201_cb_econ_model_frontiers/Popper_paper.pdf#page=1) models how capability can be devoted to its own improvement. [Data generated by one task](https://arxiv.org/pdf/2606.10127#page=1) can affect other tasks. | Record internally consumed service and transferred learning. Falling external sales can accompany increased productive use. |
| [Investment income and ownership](https://arxiv.org/pdf/2502.11264#page=3), [incomplete markets](https://arxiv.org/pdf/2605.05127#page=1) and [endogenous fertility](https://arxiv.org/pdf/2606.22037#page=1) introduce other mechanisms. | A single planner cannot identify wages, saving by ownership class, demographics or national incidence. Reconcile with [actual international payments](payments.md) before claiming a national loss. |

A discriminating test would follow a production cell and its suppliers through one complete expansion. Before observing the next order, list all paid work per addition and per active unit, services provided once for the fleet, commissioning dates and labor used to expand suppliers. Check how much accepted output is diverted into the cell's own expansion. Find the first requirement that grows less than proportionally and whether a new method bypasses it. A calendar forecast would also need signed orders and actual delivery times.

## Checks

From the repository root run `just verify-growth` with the locked environment. This verifies the [aggregate calculations](reproduction.json), [27 schedules](transition.json), [63 cutoff problems](assurance.json) and 225 exact primal and dual pairs with no optimizer. [Model tests](test_reproduction.py) cover both limit orders, the analytic trade frontier, the saving rule and the timing reversal. [Schedule tests](test_transition.py) check the information dates, isolated production, perturbations to either witness, missing or surplus proofs and a comparison to the independent first-shipment formula.

Run `just verify-growth-data .local` with [15 documents](reproduction-evidence.json) under `.local/reproduction/work/` and cached SciPy 1.18.1 and NumPy 2.5.5 wheels. This checks 37 passages, rebuilds every optimization and compares exact objective values. Run `just verify-proofs` for the library and [the reader](../../proofs/CheckGrowth.lean). The reader checks nine named integer rows in the Git results against the application. [The driver](reproduction.py) also verifies the code-generated table. Lean proves the stated mathematics. Python reconstructs and checks the specific linear programs. No empirical premise is a Lean axiom.

[Release growth-v1](../../releases/growth-v1.json) pins the code, exact witnesses and 15 inputs. With the [restored archive](../../releases/), run `just replay growth-v1 growth`, `just replay growth-v1 growth-data`, `just replay growth-v1 knowledge` and `just replay growth-v1 cached-growth proofs/.lake/packages`.
