# Who gains when machines make machines?

**With free software, a manufacturing specialist and a computation specialist can become more dependent on each other.** If the AI also teaches each how to make the other's best physical equipment, the gain from exchange disappears in this example. Physical diffusion, rights to use equipment and the time needed to build new stock matter separately.

[Capital and consumption](reproduction.md) · [If either side can stop deliveries](exit.md) · [Exact schedules](transition.json)

## A two-location economy

A working pair consists of one machine M and one unit of execution equipment H installed together. Think of an automated line and its local inference capacity. A pair supplies one attempt per full period. No operator, integration time or design work is required in the first calculation. Attempts split continuously. New units cannot work until next period. Existing equipment survives at rate s irrespective of utilization. Only new production can be shipped. Unused goods can be discarded.

| Output per attempt | Make M only | Make H only | Domestic complete pairs |
|---|---:|---:|---:|
| F, the machine specialist | 6 | 1.5 | 1.2 |
| U, the execution specialist | 2 | 3 | 1.2 |
| Either after full diffusion | 6 | 3 | 2 |

All coefficients, time periods and starting ratios are chosen for transparency. The two domestic rates are deliberately equal. M and H each require time from the same pool, so the cost of a domestic pair in F is 1/6 + 2/3 = 5/6 of an attempt. If making energy capacity for each pair itself needs another 1/6 of a pooled attempt, even the best joint rate falls from 2 to 1.5. An outside, geographically fixed electricity ceiling is different again.

[Eaton and Kortum](https://bpb-us-w2.wpmucdn.com/campuspress.yale.edu/dist/c/4257/files/2023/09/Trade-in-capital-goods.pdf#page=1) study production and trade in capital goods. The problem here strips away demand and market structure to ask what can be built. In the US–China application, the [robot fleet](fleets.md) is a candidate source of machine services. The [trade evidence](trade.md) shows why installations cannot establish who can build new machines. Manufacturing execution hardware, having chips available locally and being able to run them productively are distinct. Assigning China to F and the US to U would require evidence on **all four** production rates and delivery rights. A third producer of an indispensable input would require another location.

## Exact balanced growth

Let u be the fraction of M from F delivered in U and v the fraction of H from U delivered in F. Both lie in [0,1]. To make the upper bound harder to prove, allow shipments in the opposite directions without loss. All deliveries here occur with domestic completions. The object is the greatest sustainable proportional growth of positive stock, with no consumption. Write q = uv and g for the rate of additions.

```text
If 6q ≤ 1, g = 6/5.
If 6q > 1, g = 12q / (3q + √(q²+8q)).
The one-period gross multiplier is s+g.
```

When trade helps, let F use f pairs entirely for M and U use z pairs entirely for H. To add gf and gz pairs at the two sites we need u(6−g)f = gz and v(3−g)z = gf. Multiplication gives the root equation q(6−g)(3−g) = g². The smaller positive rate satisfying both physical requirements gives the expression above. When it would be no better than 1.2 each location can instead grow domestically.

It is not enough to solve the specialized case. Could a mixed strategy, reverse shipment, imbalance or shifting composition beat it? Weight the four stocks by

```text
F    g/6 for M,     1−g/6 for H
U    r(1−g/3) for M,   rg/3 for H.
```

Choose positive r so a transfer never increases weighted value in either direction. At the stated g this is possible. Every activity's weighted new production is then at most g times its weighted capacity. [The cumulative bound](reproduction.md#a-check-that-stacks) applies at every horizon with one set of weights. A path of positive paired stocks attains equality. This pins down a maximum sustainable scale factor. It leaves room for short-run catch-up or redistribution from an unbalanced start.

### Same growth, different geography

With specialization, z/f = u(6−g)/g and r = g/[2u(3−g)]. Thus the relative accounting values rz/f = (6−g)/[2(3−g)] agree for two directions of the same loss even when relative installed stocks do not.

| Delivered M | Delivered H | g | Pairs in U per pair in F | Weight of one U pair | U/F weighted values |
|---:|---:|---:|---:|---:|---:|
| 1/3 | 1 | 1.5 | 1 | 1.5 | 1.5 |
| 1 | 1/3 | 1.5 | 3 | 0.5 | 1.5 |
| 1 | 1 | 2 | 2 | 1 | 2 |

These are shadow valuations supporting a physical bound. They need not coincide with contract prices, national income or a division anyone would accept. For 6q ≤ 1 the domestic path can start at many ratios. A preferred split is unidentified.

[GrowthTrade.lean](../../proofs/ResearchLab/Economics/GrowthTrade.lean) defines the feasible `step`, shadow `weights`, `val` and `frontier`. Theorems `bound`, `possible_weights`, `formula`, `scale_value`, `local_path`, `specialized` and `optimal` give the upper and attainable paths. Theorems `trade_gain`, `horizon`, `binding` and `composition` give the strict threshold, multistep bound, tight prices and relative value. [GrowthCases.lean](../../proofs/Studies/GrowthCases.lean) checks the concrete rates in `inverse` and `direction`.

## Six investment decisions

Start F with one pair and U with two. Each round permits 1/10 of the full attempt per pair and retains 90% of installed stock. A new component now needs its original time plus d units of scarce design effort from the same pool. Thus an M in F costs 1/6 + d and an H there costs 2/3 + d. This represents ongoing customization, applied to every new component. A single program serving all units would have no such marginal cost once the design exists.

Maximize **terminal paired stock**, summed over locations. There are no side payments, idle-time costs, orders or intermediate consumption. Optimize the closed path again under every technology. In the next table shipments are immediate with no loss. The initial mix need not be ideal after the change.

| Technology | d | Without exchange | With exchange | Increase over isolation | Fraction of joint stock lost to isolation |
|---|---:|---:|---:|---:|---:|
| Expensive design | 1/4 | 2.5772 | 2.9843 | 15.80% | 13.64% |
| Design 99.9% cheaper | 1/4000 | 3.3771 | 5.3088 | 57.20% | 36.39% |
| Free design | 0 | 3.3785 | 5.3147 | 57.31% | 36.43% |
| Free design and both physical recipes everywhere | 0 | 5.3147 | 5.3147 | 0 | 0 |

When design takes the same effort everywhere, it dilutes comparative advantage in fabrication. Removing that common work exposes the remaining differences. Full diffusion is a second intervention. It improves domestic options and eliminates the need for cross-border trade for this target. In all rows the [cost of ordinary consumption](reproduction.md#why-consumption-can-fall) is outside the accounting.

## Would both sides agree?

With free design, consider two opposite directional losses, still without extra delay. In isolation F ends with 1.1262 pairs and U with 2.2523. Compute the world maximum and then minimize and maximize F's part subject to attaining it. In both cases the extrema coincide. In each, one party would be worse off than if it refused to participate.

| Delivered M, H | World | F at maximum | U at maximum | Both can veto at start | Also protected after each round |
|---|---:|---:|---:|---:|---:|
| 1/3, 1 | 4.5679 | 3.5050 | 1.0629 | 4.2162 | 4.0239 |
| 1, 1/3 | 4.5679 | 0.5314 | 4.0365 | 4.2265 | 4.1517 |

The first veto requires both final stocks to reach their own separate maxima. The last column also requires the [ability to continue alone after an interruption](exit.md). F can have anywhere from 1.4495 to 2.4158 at the lossless joint optimum, so the single reported total hides a range of distributions. The sharp directional reversal in this example depends on the inherited stock, the survival rates, the horizon and the ban on reallocating old equipment.

Two further checks matter.

* With u = v = 1/3 the balanced expansion test gives no gain. Start instead with four M and one H in F and the opposite in U. The six-round maximum rises from 3.1117 to 3.2544 by better use of existing capacities. An initial veto wipes out that improvement. The long-run result and the short-run decision answer different questions.
* Impose external operating ceilings of one and two pair-attempts in the two locations, measured in the shorter rounds. The lossless maximum falls to 4.4057. Capping F alone at one or U alone at two, with ten available elsewhere, gives 4.8924 either way. The range for F at that same maximum changes from 0.9000–1.6873 to 2.3051–3.0924.

[GrowthCases.lean](../../proofs/Studies/GrowthCases.lean) checks the sign comparisons in `distribution` from the exact quantities. The [schedule builder](transition.py) and [162 witness pairs](allocations.json) establish the solver outputs. See [the verification method](exit.md#checking-the-optimizer) and [commands](reproduction.md#checks).

## A test for the United States and China

Obtain comparable completion records for two cells in each location. Each needs a record of machine production, local execution capacity added, paid services, shared design work, energy, uptime, qualification losses and foreign content. Record ownership, import permissions and whether an extra shipment is actually available to this buyer. Measure the costs of the first installation and the hundredth separately.

Freeze an isolated and a linked expansion calculation before scoring delivered, accepted capacity. Count domestic substitution and independently check which new method was transferred. A common recurring bottleneck falling with AI predicts an increase in the relative importance of the remaining local advantages in this example. If productivity converges in the physical activities themselves, the opposite result becomes plausible. A higher [software trade balance](payments.md) does not decide between those mechanisms.
