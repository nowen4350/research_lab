# Who earns the gain when most office tasks cost a thousandth?

**When machines limit output to 4.9 times its old level, the original workers lose 22.6% of their purchasing power. When labor limits output to five times its old level, they gain 122.3%.** World consumption more than doubles in both cases. The difference is which input a firm must bid away from another user to deliver the last order. When both run out together, even observing both final prices and quantities leaves the sign of the wage change open.

This is a one-period thought experiment. Workers can finish more orders, move to other work or lose paid hours. They initially hold no capital. Owners receive the returns on physical resources and capacity. All endowments and preferences are hypothetical.

## Where the hours go

Think of an order as a completed installation with a design, documentation and human approval. It used to need one office hour and one machine slot. The new method replaces 80% of those hours. Every replaced hour costs **0.001 of the old wage each time it runs**, including execution. The remaining 20% and the slot are indispensable. Both methods remain available. There is one office hour, one unit of a physical good and initially ample machine time. Only one of the 4.9 or 5.1 slots was used before the change. An hour transferred to other work produces another 0.35 physical units.

| Change from the old method | Orders | Physical consumption | Hours moved | Hours idle | Real hourly pay | Original workers | Owners | World |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Before | 1 | 1 | 0 | 0 | 1 | 1 | 1 | 2 |
| 4.9 slots | 4.900 | 1.003 | 2.0% | 0 | 0.774 | 0.774 | 3.660 | 4.434 |
| 5.1 slots | 5.000 | 0.996 | 0 | 0 | 2.223 | 2.223 | 2.241 | 4.463 |
| 5.1, weaker substitution | 4.007 | 1.066 | 19.9% | 0 | 0.873 | 0.873 | 2.495 | 3.369 |
| Same elasticity, pay floor of 0.60 | 2.871 | 0.998 | 0 | 42.6% | 1.322 | 0.759 | 2.203 | 2.962 |

The last four columns are [consumption equivalents](incidence.json) at old prices. Each group starts at one. With 4.9 slots, 0.80 hours disappear at the old volume and 3.9 additional orders restore 0.78. Workers buy **71% more orders** (0.500 to 0.855) yet **65% less physical consumption** (0.500 to 0.175). Owners buy the other 4.045 orders and 0.828 physical units. At five orders, the remaining tasks absorb the entire labor force.

The worker column averages over **everyone originally employed**. With a binding pay floor, firms cannot hire for the 0.35 job. An employed worker gains 32.2% while an idle worker without insurance receives zero. Average earnings fall 24.1%. These comparisons omit leisure, transition costs and inequality within a job.

## What clears

Everyone sees technology, capacity and rules before trading. Firms and households take prices as given. There is no saving, borrowing, strategic withholding or cost of discovery. Take the physical good Y as numeraire. Let X denote orders, p their price, w the wage, r the rent per slot, H installed slots and b outside productivity. Write a for remaining hours per order, t for cost per replaced hour and k = (1−a)t. A firm pays either w+r or aw+k+r. It uses the cheaper method, so automation requires w ≥ t.

Use the [two-service study's CES demand](terms.md#what-reverses-it) with common equal weights and substitution elasticity σ. Households spend their entire incomes. Utility maximization gives X/Y = p^(−σ). The exact cost index relative to old prices is

    P = [(1 + p^(1−σ))/2]^(1/(1−σ)),    P = √p at σ = 1.

Thus each household buys its income share of both outputs. The first two experiments use σ = 1, the last two ½. Initially X = Y = p = w = P = 1 and r = 0. If n orders are assisted, M hours move, E hours are paid and C physical units go into additional slots, clearing requires

    E = X−n + an + M ≤ 1                 Y = 1 + bM − kn − C
    R = rX − C                           pX + Y = wE + 1 + R.

Workers get wE/P and owners (1+R)/P. The [old payment ledger](../productive-capacity/income.md#follow-one-payment) holds volume fixed. Here the order price already pays for execution. Subtracting a lost wage or invoice from resources would count the same event twice. A pure royalty would belong in the seller's income and the buyer's costs, with no direct deduction from Y.

## Who earns the scarce return

With t below b, every order uses the new method. For a legal floor F put m = max(b,F) and d = am+k. Let B = b when F ≤ b and zero otherwise. At fixed capacity,

    X = min(H, 1/a, (1+B)/(k+aB+d^σ))
    Y = 1 + B(1−aX) − kX                p = (Y/X)^(1/σ).

The third limit solves demand with w = m and r = 0. Unused office hours take the outside job when available. Otherwise they are rationed at the floor. If slots alone bind, w = m and r = p−d. If labor alone binds, r = 0 and w = (p−k)/a. At five orders the latter gives **0.992 physical units per hour**. A cost index of 0.446 makes that a large real raise despite a small nominal cut.

At H = 1/a and p > d, any wage from m through (p−k)/a clears with r = p−k−aw. Workers can lose or gain precisely when **m < P < (p−k)/a**. Here real pay ranges from 0.784 to 2.223. In the unit-elastic example with no floor, demand at the fallback wage exceeds five. For **every 1 < H < 5**, p = 1.35/H−0.0708 exceeds 0.1992, so 0.35/√p stays below one. For **every H > 5**, labor binds and workers gain. The jump depends on fixed input proportions.

Let firms add z slots at physical cost C = z²/(2η). Competition gives z = ηr. Subtract C from Y and add z/η to d when solving demand beyond H. The excess of Y over X(d+z/η)^σ decreases strictly until labor binds or demand clears. Starting at 4.9 slots, η = 0.5 gives 4.965 orders and real pay **0.782**. At η = 1 the last tenth of a slot costs 0.005 in total, five orders clear and real pay reaches **1.094**. The reversal survives a rising supply curve.

## What breaks the gain

Better outside jobs can undo the loss. At 4.9 fixed slots workers break even when H b² = 1−kH + (1−aH)b, or **b = 0.45291**. Workers gain above this root while slots bind. When σ falls to ½ at the original b, demand instead stops at 4.007 orders. Extra slots beyond that earn nothing.

Even with five orders and no job loss, recurring costs can reverse real pay. At σ = 1 with slack slots and labor binding, p = a−k. Real pay exceeds one exactly when a−2k > a√(a−k). Setting u = √(a−k) gives the boundary 2u²−au−a = 0. At a = 0.2 the break is **t = 7.873%** of the old wage per replaced hour. With the same 0.1% charge plus overhead bringing the total to 7.8% or 7.9%, real pay is 1.014 or 0.995. Labor still binds through 8.125%.

At still higher costs firms can keep the old process. For b < t < 1 without a floor, coexistence requires w = t, n = (X−1)/(1−a) and Y = 1−t(X−1)−C. With fixed slots, replace the demand limit by (1+t)/(t+t^σ). At t = 0.60 and 5.1 slots the market supports 5/12 assisted and 11/12 old orders. At t ≥ 1 the original allocation works.

## Who spends the gains

With common tastes, a tax on economic rents rebated equally to former workers leaves demand unchanged. The fraction of total owner income needed to restore the cohort average is max(0,P−wE)/(1+R). It is **6.19%** at 4.9 slots. This assumes fixed rights, full collection and no change in supply incentives.

Owning assets from the start is different. If workers already held fraction f of both assets, they would also have earned f initially. At 4.9 slots, 0.774 + 3.660f beats 1+f above **8.51% ownership**, using unrounded values.

Change only preferences. Workers spend fraction q on orders and owners 1−q, keeping initial prices and quantities fixed. With 4.9 slots binding and a tax fraction T, each unit of pretax asset income induces order spending of D = (1−q)(1−T)+qT. Clearing gives

    p = [qb + D(1−dH)] / [(1−D)H]       real worker income = [b + T(1+R)] / p^q.

Check p ≥ d or discard this regime. At q = 0.40, the earlier tax leaves workers at **0.805** because the cost index and rents both change. Without tax, moving q from 0.58 to 0.59 raises their real income from **0.985 to 1.017** with identical production and hours. The sign depends on who buys the cheaper product.

## US and China

Restore common tastes and allow frictionless trade in orders, physical goods and slot services. Workers stay put. Give a country fractions s of workers, g of physical supply and v of slots by **location**, with rights to fractions u of physical income and j of slot income by **residence**. Use proportional employment and allocate any slot expansion with the installed industry. There are no external transfers or net capital flows. Following [the distinction between sales and ownership](payments.md#follow-the-owners),

    resident real income = (s wE + u + jR)/P        initial = s+u
    net exports in Y = (g−u) + (v−j)R.

Net exports offset net foreign factor income. This closure cannot predict a current-account imbalance. For R > 0, residents gain exactly when jR > s(P−wE) − u(1−P).

Try **two slots** and assign the US role s = 0.8, g = v = 0.5 and u = 0.1, with China taking the remainder. These invented roles are reversible. The purpose is to hold production geography fixed while varying ownership.

| US share of slot income | US real income | China real income | US net exports |
|---|---:|---:|---:|
| Before, either share | 0.900 | 1.100 | +0.400 |
| 10% | 0.626 | 2.483 | +0.827 |
| 90% | 1.724 | 1.385 | −0.027 |

The US role recovers its initial income at **29.96% ownership**, but runs a deficit only above **87.50%**. In the low case even all domestic owner receipts of 0.207 Y cannot cover the 0.342 Y worker gap. Global production gains alone do not fund a domestic guarantee. The high case can cover it with 32.25% of resident owner income.

## Evidence and checks

[Acemoglu and Restrepo, p. 10](https://shapingwork.mit.edu/wp-content/uploads/2023/10/acemoglu-restrepo-2019-automation-and-new-tasks-how-technology-displaces-and-reinstates-labor.pdf#page=8) separate displacement from demand for remaining work. [Aghion, Jones and Jones, p. 9](https://web.stanford.edu/~chadj/AI.pdf#page=9) explain how a relative price decline can shrink a sector's expenditure share under complementarity. [Fan, p. 3](https://arxiv.org/pdf/2504.04047v2#page=3) models mobility varying with skill distance, a challenge to a common fallback job. None supplies the scenario parameters. The [search and archive record](incidence-evidence.json) logs eight local title and abstract queries, both snapshots and misses including two titles. The local Fan hit lacked full text. The growth PDF reuses [hosts-v1](../../releases/hosts-v1.json).

For a real comparison, match accepted orders and machine time across plants before and after a price change. Measure repeat charges, spare slots, bids for the next slot, remaining hours, subsequent earnings including zeros, household spending shares and ultimate ownership. Substitution between providers alone cannot identify σ. If time per order varies with slot prices, the sharp joint limit fails. No national ranking or duration of unemployment is identified.

Run from the repository root. The [calculator](incidence.py) prints all results without flags. The [tests](test_incidence.py) check a grid of 7,200 economies, 25,000 seeded numerical stresses, 24,771 feasible alternatives in 162 mobile economies, 15 comparisons with the earlier CES calculation and 972 trade allocations. This is exploratory. Success requires clearing, budget balance and both signs under the stated changes.

```sh
python3 research/capital-worlds/incidence.py --check
uv run --locked --offline python -m pytest -q research/capital-worlds/test_incidence.py
PYTHONPATH=. uv run --locked --offline python research/capital-worlds/incidence.py --root .local
```

Only the last command needs private inputs. It verifies three PDF digests and six passages under `.local/office-incidence/v1/`. No replay downloads anything.

[Release incidence-v1](../../releases/incidence-v1.json) pins this calculation. Run `just replay incidence-v1 incidence`, `just replay incidence-v1 incidence-data` and `just replay incidence-v1 knowledge` with the pinned environment and inputs.
