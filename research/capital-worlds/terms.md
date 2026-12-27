# Can the producer of abundance get poorer?

**Yes, even with buyers and sellers behaving competitively.** Suppose a free program quadruples output per unit of computing hardware and leaves a complementary machine service unchanged. In one deliberately stark economy, world consumption rises 60%, yet the specialist that supplies computing loses 36% of its purchasing power. Give the improvement to the complementary industry and the result switches countries. The hardest question is what customers can substitute.

[Revenue sharing and trade conflict](settlement.md) · [Who gains within a country](scope.md) · [Inputs](execution.md) · [Calculations](service-trade.json) · [Checks](hosts.md#checks)

## Four distinct changes

A free copy can leave every real constraint unchanged if all users already have the design and it saves no execution time. It can wipe out a [software fee](payments.md), alter the [price of recorded capital](repricing.md), or make producing the next [physical machine](reproduction.md) cheaper. This experiment instead gives the design a specified physical productivity effect and asks who captures the benefits **after world prices adjust**. No exchange rate or dollar comparison is needed. A 99.9% reduction in creation cost does not imply a thousandfold improvement in useful output.

This is a small case of the [terms-of-trade mechanism in Bhagwati](https://irving.vassar.edu/faculty/gj/FTU/trade/literature/bhagwati-immizerizing.pdf#page=2). [Romer](https://paulromer.net/posts/2015/pdf/Endogenous.pdf#page=4) distinguishes nonrival use from exclusion. We start after discovery and grant access to everyone. There is no competitive equilibrium argument here for financing a costly first discovery. [Aghion, Jones and Jones](https://web.stanford.edu/~chadj/AI.pdf#page=9) discuss declining expenditure on automated tasks under complementarity. [Jones and Tonetti](https://web.stanford.edu/~chadj/JonesTonetti_Automation.pdf#page=2) explore weak links in aggregate growth. We add separate sellers, production claims and a supply game. The parameter choices below are judgments.

## Competitive benchmark

Consider a two-country economy with two final services. Each uses its own fixed physical asset. Both services are traded without transport charges. One service has potential quantity X, the other Y. All output is sold. Neither depreciates within the period. There is no saving, entry, fallback labor income, other good, rent on the design or foreign debt. Everyone wants the same combination of services. Give a household receiving quantities x,y the consumption index

    U(x,y) = 2xy/(x+y), with zero at the origin.

This is a symmetric CES index with elasticity of substitution 1/2. Normalize Y to one, write k = X/Y and make Y the unit of account. Market clearing supports the relative price of X at 1/k². Quadrupling X cuts its unit price to 1/16 and its total receipts to 1/4.

Here is the household check. At those prices the value of any bundle times 2k²/(1+k)² bounds its utility. The difference equals 2(x−ky)²/[(x+y)(1+k)²] when x+y is positive. Spending income on the market proportions attains the bound. With claims to fraction s of X receipts and t of Y receipts a country buys fraction (s+kt)/(1+k) of each world output. Its equivalent consumption at the initial proportions is

    A(k,s,t) = 2k(s+kt)/(1+k)².

The other country owns the remaining shares. Their demands clear both markets and real incomes add to 2k/(1+k). These are comparable physical bundle equivalents under common preferences, with an explicit price response. They are not national accounts or a claim that utility is generally additive across people.

| Full production | World | X specialist | Y specialist |
|---|---:|---:|---:|
| X = 1, Y = 1 | 1 | 0.5 | 0.5 |
| X = 4, Y = 1 | 1.6 | 0.32 | 1.28 |
| X = 4, Y = 4/3 | 2 | 0.5 | 1.5 |
| X = 4, Y = 2 | 2.667 | 0.889 | 1.778 |
| X = 4, Y = 4 | 4 | 2 | 2 |

When both quantities change, multiply A(X/Y,s,t) by Y. With pure specialization the X producer breaks even against the initial half unit when Y reaches X/(2√X−1), for X ≥ 1. Even at X = 1,000 increasing the complement from 16 to 17 flips the result. If both quantities increase together, every initial owner benefits proportionally. This is one reason to study whether control software can also speed up the construction of physical capital.

## A US and China stress test

For k > 1 the initial owner's real income does not fall exactly when

    (k−1)s ≤ (3k+1)t.

At fourfold output it needs at least 3/13 as large a claim on the complement as on its own service. As k grows without limit the requirement approaches one third. Making the complement abundant matters, and so does continuing to own a share of it.

We assign the two countries production shares in proportion to [cumulative H100-equivalent arrivals and the operating robot fleet at end 2025](execution.md#two-growing-stocks). Both countries can adopt the **same** program. We separately give a fourfold gain to each service, holding the other fixed. The entire rest of the world is excluded. Units are chosen so each bilateral total starts at one and the initial world expenditure split is even. One control service and one machine service are distinct final outputs in this exercise. These quantities cannot also be counted as inputs to the same finished good.

| Which service expands | Initial share of X for the larger X supplier | Its share of Y | Full production, change in its real income | Partner change | World change |
|---|---:|---:|---:|---:|---:|
| Compute, US supplier | 85.26% | 14.84% | −7.54% | +127.66% | +60% |
| Machine service, Chinese supplier | 85.16% | 14.74% | −7.66% | +127.54% | +60% |

The symmetry is largely a coincidence of the two measured ratios. Chip arrivals include modeled flows, do not net all retirements and do not measure rentable compute. Robots differ enormously. The assignments ignore other capital, user geography, utilization, task eligibility, accounts abroad and political control. Under all nine combinations of low, central and high compute quantities, the US change in the first row ranges from −8.85 to −4.28%. The Chinese change in the second ranges from −15.93 to **+7.64%**. These extrema are sensitivity tests, without probability weights.

## What reverses it

Keep endowments at the central values. Replace only the elasticity σ in the equal-weight CES household index. For ρ = 1−1/σ the world index is [(1+k^ρ)/2]^(1/ρ), with √k at σ = 1. The unit price of X is k^(−1/σ). Each country buys its share of world income at that price.

| Substitution elasticity | US change when compute expands fourfold | China change when machines expand fourfold |
|---|---:|---:|
| 1/3 | −47.97% | −48.13% |
| 1/2 | −7.54% | −7.66% |
| 2/3 | +36.09% | +36.01% |
| 1 | +100% | +100% |
| 2 | +177.77% | +177.86% |

**Do not plug a model's own-price elasticity into this table.** [Demirer and coauthors, pp. 36–38](https://www.mertdemirer.com/Papers/Demirer_LLM_demand.pdf#page=38) report a preferred log price coefficient of −1.11 (standard error 0.22) for a model-provider demand regression with 32,539 observations. Moving a customer from one seller to another can generate that response with no additional aggregate service consumption. [Lisk, pp. 1 and 11](https://www.stern.nyu.edu/sites/default/files/2026-06/Glucksman_DavidLisk.pdf#page=11) estimates stronger substitution within a product category than across categories in a student study using composite products. [Zhang and Xia](https://arxiv.org/pdf/2612.22049#page=1) connect removal values to the distribution of winning margins. None of these identifies a household's willingness to exchange the two services above.

A more relevant observation would track changes in both delivered machine hours and useful computing tasks after a relative supply change, alongside quality-adjusted prices. Under the stated CES demand system, the slope of log relative quantity against log relative price is −σ. Use independent supply changes, measure concurrent quality and demand shifts and hold the definition of both services fixed. If most computing is an intermediate input, use the corresponding production problem and measure pass-through to final demand. Output-price declines alone cannot select a row.

## A government can coordinate only its own supply

Now let each country jointly choose how much of each of **its own** services to offer. Both move at once. Unoffered capacity is worthless this period. There is no domestic bypass, discriminatory price or subsidy. Income accrues only on actual deliveries. The resulting market-clearing prices are those above at σ = 1/2. This is a strong coordination assumption. Dispersed price-taking sellers lack this incentive individually.

For k ≥ 1 and t < 1/2, put u = (1−s)k. There is a Nash equilibrium with the partner supplying all its output, Y fully supplied and total sales of X equal to

    Z = min(k, (1+2u)/(1−2t)).

To see the logic, denote total supplies by x,y and the partner's by u,v. With r = x/(x+y), the first country's income divided by two is yr−u(1−r)²−vr². At any r it can expand until one of its two available capacities binds. The remaining problem maximizes the minimum of two straight lines less the same quadratic. The [proof](../../proofs/ResearchLab/Economics/DividedSupply.lean) bounds **all simultaneous changes in both quantities**. It certifies this equilibrium without claiming uniqueness.

Supply is curtailed here exactly when [2(s−t)−1]k > 1. At central shares the threshold in either experiment is 2.449. It ranges from 1.982 to 4.943 across the chip combinations. It need not equal the point at which full production becomes worse than the old world.

| Fourfold capacity | Units sold out of 4 | Supplier gains from coordination | Partner loses | World loses |
|---|---:|---:|---:|---:|
| Compute | 3.099 | 0.00557 | 0.09348 | 0.08791 |
| Machine service | 3.101 | 0.00555 | 0.09319 | 0.08764 |

All changes in this table are **relative to selling the full four**, in units of initial world consumption. At the compute equilibrium the producer still loses 6.43% relative to its own old income. The partner loses roughly 16.8 times the producer's small gain from holding back. That leaves room for a transfer between 0.00557 and 0.09348 units to restore full supply. This interval compares allocations, assuming a binding agreement and a costless transfer of the common bundle. [Can either party be trusted to deliver?](settlement.md)

## What is proved

[RealTerms](../../proofs/ResearchLab/Economics/RealTerms.lean) proves the household bound, budget, demand optimality, clearing, change, threshold and a coalition optimum in `support`, `budget`, `demand`, `optimal`, `clearing`, `change`, `gains`, `loss`, `peak` and `expanding`. [DividedSupply](../../proofs/ResearchLab/Economics/DividedSupply.lean) proves the two-output certificate in `receipts`, `difference`, `sufficient`, `scaled`, `upper`, `stable` and `curtail`. [TradeScale](../../proofs/Studies/TradeScale.lean) checks `first`, `compute` and `machine` with the exact rational inputs. The [reader](../../proofs/CheckHostPanels.lean) compares six records including the [chip series](chip-receipts.json) and [stock](vintage.json) as restated in [the results](service-trade.json). [Python](service_trade.py) verifies each of 144 equilibria with best responses and computes 112 elasticity cases. The [tests](test_service_trade.py) compare deviations, alternative scales and clearing. Only the harmonic case is formalized. Every cross-country mapping and technology shock is hypothetical.
