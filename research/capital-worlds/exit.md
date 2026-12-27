# What has to reach the buyer after a cutoff?

**A guarantee on cargo already underway can be more important than the cost of writing software.** In the [six-round production example](specialists.md#six-investment-decisions) with free design, moving from 41% to 42% protected cargo restores 99.48% of the potential trade gain with one round of extra transit. Add another round and 42% restores none. These percentages describe a minimum physical delivery under a specified interruption. They are neither probabilities nor estimated fractions for a route.

## The decision

Both parties know installed stock, production technologies, survival, delays and enforceable guarantees before making an investment. At each round, production and dispatch decisions are simultaneous. The investment plan is common until a cutoff. An observer can stop trade after any round, having seen departures and landed quantities. A stop cancels new exchange permanently. Already dispatched inbound goods arrive on their original schedule at the specified minimum fraction. No stranded exports return. Either party can then choose a separate domestic continuation. Counterfactual continuations cannot lend resources to one another.

Choose the largest terminal world stock on the uninterrupted path such that **each party can still end with its own isolated optimum** after every stop and if there is no stop. This is a strong participation constraint. It does not maximize the outcome in the worst world, promise each party its full path with trade, or provide a sufficient condition for strategic cooperation. Physically safe trade can still be refused. The observer need not want to cause a cutoff. Later we relax the floor.

## A threshold before the first shipment

For a balanced stock of one pair the best isolated gross factor with free design is G = 0.9 + 0.1 × 1.2 = 1.02. Weight a machine and an execution unit by (0.2, 0.8) in F and (0.6, 0.4) in U. The two goods have equal weighted returns per attempt within each location. Even an imbalanced domestic production path cannot exceed G times its initial weighted balance per period. A paired domestic stock attains it.

Let x and y be the first departures at each source's weights. Let p be the guaranteed fraction inbound to F and q inbound to U. In transit these goods miss L periods of production, so D = G^L. H sent from U to F can at most double its weighted amount, and M from F to U can at most triple it. This covers mixed and reverse shipments. A cutoff directly following departure requires

```text
D x ≤ 2 p y       D y ≤ 3 q x.
```

Any earlier unbalanced domestic production can only tighten these bounds. Every nonzero opening needs both departures positive. Multiplying and canceling gives **6pq ≥ D²**. Waiting another round to start changes neither inequality. Below the threshold, there can be no first exchange.

This is also attainable for positive delay with time to land, divisible goods and no outside capacity limit. Take the initial pair counts of one and two, send 0.1 M from F and h = 0.15q/D units of H from U. Keep domestically paired stocks of 1 and 2.04 − 0.4h. Grow each domestically during the intervening L−1 rounds. At landing, with actual fractions i ≥ p and j ≥ q known in time to direct domestic effort, rebalance into

```text
F    D + 0.8 i h                  ≥ 1.02 D
U    D (2.04 − 0.4 h) + 0.06 j    ≥ 2.04 D.
```

Each has at least its isolated benchmark, and strictly more if it receives more than guaranteed. Grow domestically thereafter. The single exchange suffices for a gain when full delivery improves at least one fraction. If both promises equal full delivery and the gate binds at equality, an opening may only break even. Guaranteed fractions are lower bounds known before investment. A firm unable to redirect its domestic effort could fall short.

| Extra transit L | Equal minimum each way | Minimum one way if the other is perfect | Share of the gain at 42% | At 43% |
|---|---:|---:|---:|---:|
| One round | 41.6413% | 17.3400% | 99.48% | 99.55% |
| Two rounds | 42.4742% | 18.0405% | 0 | 96.87% |

The last two columns reoptimize all decisions. Share of gain means (protected world − isolated world)/(unrestricted world − isolated world) at the same delay. At one round the isolated total is 3.37849, the unrestricted total is 4.98478 and the 42% solution gives 4.97636. For one-way guarantees exactly at 17.34%, the optimized share is 94.44% in one direction and 94.32% in the other. The size of the discontinuity depends on technology and the exact floor. No inference about historical trade from these invented numbers is warranted.

## Why cheap design can change the sign

Let d denote common design time per new physical component. Domestic requirements in the two locations are (1/6+d, 2/3+d) and (1/2+d, 1/3+d). Divide each pair by its sum to obtain domestic weights. With one tenth of a full attempt per round, define

```text
G(d) = 0.9 + 0.1/(5/6+2d)
minimum product p q = G(d)^(2L) × (1/6+d)(1/3+d) / [(1/2+d)(2/3+d)].
```

The proof uses the same upper ratios and arbitrarily small matched shipments that both places can rebalance. For equal guarantees take the square root. If cargo also loses a fraction 1−r of useful capacity each round in transit, multiply each delivered fraction by r^L. Equivalently replace G by G/r for the required contractual fractions.

| Normal delivery after one extra round | Isolated | Unrestricted | At 50% guaranteed with every exit protected |
|---|---:|---:|---:|
| Expensive design, d = ¼ | 2.5772 | 2.9889 | 2.5772 |
| 99.9% cheaper, d = 1/4000 | 3.3771 | 4.9800 | 4.9757 |
| Free design | 3.3785 | 4.9848 | 4.9805 |
| Free design and full diffusion | 5.3147 | 5.3147 | 5.3147 |

With common design effort nearly gone, the specialist's relative cost advantage grows. But the outside option also compounds faster during a delay. At **48% protected both ways**, an eight-round wait blocks the expensive technology (48.56% required) and permits the cheap one (47.84%). At nine it permits the expensive one (47.34%) and blocks the cheap one (48.79%). This is a separate horizon long enough to deliver. The two threshold sequences have a strictly increasing cheap-to-expensive ratio because G is larger for the cheap design. At free design with a 46-round wait even complete delivery cannot meet the growth benchmark. The expensive case has G = 0.975, so domestic capacity shrinks. This is essential to interpreting the long waits.

### When goods age

Charging depreciation only after installation lets shipping serve as storage. In the expensive case the unprotected world maximum with one period of shipping is actually a little higher than with immediate delivery (2.9889 versus 2.9843). This artifact disappears when goods age throughout shipment (2.8955). At 50% guarantees, taking two periods and free design, the no-aging optimum is 4.66462 of 4.66473. With 10% decay in transit per period the maximum before exit constraints is 4.25546. Imposing the same guarantees removes the entire trade gain. At nine periods both technologies fail the 48% test with this decay. Measure obsolescence and the option of storage at home before treating shipping time as a single physical loss.

### Allow small losses

With no protected cargo, reduce the requirement below each isolated terminal benchmark by a common fraction, including on the uninterrupted path.

| Loss tolerated | Share of one-period trade gain restored |
|---:|---:|
| 0 | 0 |
| 0.1% | 15.79% |
| 1% | 66.25% |
| 5% | 91.56% |
| 10% | 98.79% |
| 2/17 = 11.76% | 100% |

The final row solves the inverse problem. Retain the entire normal-world maximum and maximize the common fallback fraction. It is exactly 15/17. With extra slack a and b on the two landing accounts and conversion factors A and B, the first inequality becomes D x ≤ a + A y, the second D y ≤ b + B x. Below the gate, x ≤ (D a + A b)/(D² − AB). Initial inventories outside the benchmark, redistribution and credit need their own dates and evidence before applying the zero-slack result.

## Proof and scope

[Assurance.lean](../../proofs/ResearchLab/Economics/Assurance.lean) proves the single-round domestic inequality in `account`, the fallback requirement in `cover`, the algebraic gate in `first_iff`, exclusion at any first date in `frozen` and the slack bound in `buffer`. Theorems `rebuildable`, `sized` and `launch` construct feasible reallocations at arbitrary positive domestic rates with equal gross growth, arbitrary positive starting paired stocks and a common lag. This proves feasibility of departure and landing from the stated multipliers. The application to successive intermediate domestic rounds uses the balanced domestic rate.

[Delivery.lean](../../proofs/Studies/Delivery.lean) proves the conversion bounds, exclusion and numerical threshold in `outward`, `gate` and `threshold`. Theorems `factory`, `compute` and `opening` verify the physical first shipment above. [GrowthCases.lean](../../proofs/Studies/GrowthCases.lean) checks the design thresholds, lag reversal and selected numerical contrasts in `condition`, `reversal` and `crossing`. The Lean statements have explicit hypotheses on accounting and technology. The interpretation as a shock to an economy is a modeling choice.

## Checking the optimizer

[transition.py](transition.py) generates dated inequalities, assigns spending, deliveries, aging and optional external ceilings, and solves six problems per schedule. The closed objective separates, so both domestic maxima must be attained in its optimum. The next problems maximize world stock, find the two extreme F shares at that total, impose terminal floors, then protect each cutoff without guaranteed cargo. [assurance.py](assurance.py) varies the guarantees and the allowed losses and solves the inverse floor problems.

For each of the [27 schedules](transition.json) and [63 additional problems](assurance.json), the repository contains [base](allocations.json) and [cutoff](promises.json) witnesses. For a maximization with Ax ≤ b and x ≥ 0, check Ax ≤ b, Aᵀy ≥ c, x ≥ 0, y ≥ 0 and cᵀx = bᵀy exactly. The two inequalities bracket every feasible objective. [Reproduction.lean](../../proofs/ResearchLab/Economics/Reproduction.lean) proves that comparison in `dual`. The Python program checks the instantiated rational matrices, with no solver tolerance. The [reader](../../proofs/CheckGrowth.lean) compares exact output rows separately. This division leaves matrix construction and mapping to the research question open to independent tests.

HiGHS proposes active constraints. Rational elimination reconstructs the plan and prices. Three near-boundary attempts reported unknown solver status. For these, a solution with 30% guaranteed each way proposed the support and a no-trade plan. The checker solved for the dual again at the actual parameter and accepted only equal bounds. A different support at equal objective is allowed. The 41 applicable delayed cases with full floors also agree with the independently derived threshold. See [checks and replay](reproduction.md#checks).

## What to observe

A US–China test would need separately owned and already dispatched goods, rights to recall or withhold them, verified receipts after an unexpected suspension and evidence about what capacity was actually sacrificed when they were sent. [The copper investigation](../material-pressure/cargo.md) distinguishes purchase rights, brands, routing and ownership. [The historical conflict test](../material-pressure/risk.md) found no general forecasting gain from adding geographic pressure to its context baseline. Neither measures an enforceable performance floor.

Record terms before a disruption. Include firms that declined to ship. Observe whether promises survive when fulfilling them becomes costly, whether the recipient learns in time to substitute, and whether it had already built a buffer. A guarantee based on the shipments that happened to arrive can be especially misleading when suppliers select their customers. Treat an exposed shipment as a reason to investigate, with no inference that conflict is likely.
