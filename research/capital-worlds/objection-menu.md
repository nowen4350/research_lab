# What did the seller pass over?

[Study](objection-supply.md) · [Three pipe orders](objection-pairing.md#three-different-diameters) · [Whole filing day](objection_menu.py) · [Aggregate checks](objection-menu.json) · [Filing game](objection_calls.py)

## Bring back the unopposed applications

The three pipe orders were selected among full responses at the lowest reported rate. Here is an adverse check of that selection. I had already seen the decisions and names and knew the counts of unopposed requests before recovering this buyer's remaining forms. This comparison is exploratory.

Recover all 33 original request spreadsheets for the buyer on the posting day of [15855](https://downloads.regulations.gov/BIS-2018-0006-15855/attachment_2.pdf#page=1), July 2, 2018. All 33 report 1,500 t each, 51,000 t past consumption, 85% unavailable and a 150-day lead. All list Japan, in some cases with two Japan entries. Thirty-two specify five shipments. The 33 nominal amounts sum to 49,500 t, close to the 50,488 t **market** in the common attachment discussed in the [paired study](objection-pairing.md). The 33 combinations of code, chemical fields and dimensions are all distinct. They cannot be collapsed by exact product equivalence. They could still be alternatives in one procurement plan.

| Same buyer and posting day | Applications | With this seller | Other opposition only | No opposition | Production denials | Approvals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 7304490060 | 25 | 3 | 0 | 22 | 3 | 22 |
| 7304416045 | 8 | 1 | 4 | 3 | 1 | 7 |

All four production denials coincide with this seller's objections. Other objections alone did not lead to denial here. The same grounds affecting selection could affect Commerce too.

In the first code the seller targeted **precisely the three smallest outside diameters**. Even the upper endpoint of each targeted band is below the lower endpoint of every other band. At fixed count, there are 2,300 placements on 25 otherwise interchangeable tickets. Just one gives the three lowest bands. Hold the seller's counts fixed within each reported chemistry profile and there is one such arrangement in 858. Hold the exact origin vector instead and it is one in 220. Combining that vector with the 24 chemistry ranges, shipment count, height, tensile and yield strength and hardness leaves two mixed groups of six. The lowest ranks are still one placement in 90.

These counts assume conditional exchangeability and compare ranks on lower and then upper endpoints, crediting ties. They have **no discovery-level error guarantee**. Diameter is a selected feature. Other dimensions move too. In the second product code the same lowest-diameter rule fails, including after imposing those controls. Most importantly, the small-diameter pattern makes it hard to defend attaching the seller's rate to **every** line of this buyer's filing day.

There is a falsifier even without the size fields. Through October 2018, group on buyer, posting day, code, exact origin vector and reported kg. There are 3,001 groups with repeats, of which the seller addressed at least one case in 42. In **30 of the 42** its choices vary inside the group. A common cost draw with identical values and no joint penalty would imply all or none, absent ties. That restriction fails on these coarse groups. A common buyer or code need not imply common technical eligibility.

## A game for the three qualifying applications

What if each objection carried an enforceable charge for unmet orders? The [December 2020 rule, responses on objections](https://www.govinfo.gov/content/pkg/FR-2020-12-14/html/2020-27110.htm) does not compel a purchase or sale. The charge below is an invented counterfactual. I use a deliberately small batch to show exactly where omission of the demand correlation matters. The numbers for preferences, agency response and probability of purchase are **illustrations**, with no calibration to these parties.

1. Consider three technically eligible opportunities. The buyer sees a private per-application documentation cost uniformly distributed from 0 to .1, common across the three. It chooses how many to file. A grant on an eventually active product is worth one.
2. The seller observes the menu and its own common private cost per objection, uniform from 0 to 150. It chooses a subset. Neither side yet knows which purchases will be needed. Costs are independent and products symmetric in expected value. Break ties between equal-sized subsets uniformly.
3. The agency denies an unopposed filing with probability .2, an opposed one with probability .8. First use independent decisions. An incremental denial is worth 125 to the seller, representing protection benefits. The gross benefit of opposing one request is therefore 75.
4. A supplier faces a call only on an active, contested, denied product. Actual need is independent of decisions. Marginal activation probability q is .09 for each product. This borrows the scale in the [first protocol](objection-protocol.md#one-behavioral-restriction) only for comparability. Here it is a probability of a **full** call. Require the buyer's five-delivery clock, common 1,700 t/year gross line and no opening stock. A charge λ per uncovered tonne enters the seller's payoff. No transfer to the buyer is assumed.

The model intentionally ignores other motives, backup suppliers and price bargaining. For k simultaneous full calls the least missed quantity is the largest positive demand minus cumulative capacity up to any deadline. Producing whenever possible and storing early output attains that bound. For zero through three calls the deficits are **0, 0, 1,379.18 and 2,879.18 t**. These are lost tonnes at the deadlines. The [tests](test_objection_calls.py) compare them to a time-expanded flow.

## Solve backwards

Let H(n) be expected missed tonnes on n objections. Given the active count, its overlap with n selected items is hypergeometric by symmetry. Thin that overlap by the denial probability and average the physical deficit over the resulting count. Common agency shocks can replace independent thinning. The seller maximizes

    n (75 − c) − λ H(n)       for n = 0,…,m

after m filings and a cost draw c. Call its expected number of objections R(m). A buyer of type a then maximizes

    q [0.8 m − 0.6 R(m)] − a m       for m = 0,…,3.

Integrate each private decision exactly by splitting the cost interval at the intersections of its payoff lines. The grid of actions is small enough to test all activation and denial patterns independently.

Compare three worlds with the same marginal q. In **alternatives** at most one product is ever active, choosing each with probability .09. In **independent** each is drawn separately. In **common** all three are active together with probability .09. With λ = 0 all three give **exactly the same joint distribution of applications, objections and decisions**. In each, the buyer files all three with probability .45, otherwise none. Conditional on three, the seller opposes all three or none with equal probability. Agency behavior is identical. Nevertheless expected uncovered tonnes per initial three-product opportunity are 0, 4.72 and 40.58.

| With λ = 1 | H(2) t | H(3) t | Probability of filing all three | Expected objections given three | Expected objections before filing |
| --- | ---: | ---: | ---: | ---: | ---: |
| Alternatives | 0 | 0 | .4500 | 1.500 | .675 |
| Independent | 7.15 | 20.98 | .4752 | 1.360 | .646 |
| Common | 79.44 | 180.34 | .6300 | .500 | .315 |

In the common world even a zero-cost seller pays more for adding the second or third objection than the 75 it expects to gain. It opposes exactly one when cost is below 75. The buyer responds by filing more often. The alternatives world leaves all decisions unchanged. This difference does not require an in-sample advantage, even if the observer knows every original action probability.

## What could overturn the illustration

At λ = .5 the common world again permits all three objections, with probability .164 given three filings. Correlating agency decisions completely still leaves the common seller opposing at most one at λ = 1. Using only 35% of capacity or moving the first delivery to day 67 makes even a single call risky. The alternatives world then responds too. The [full scenarios](objection-menu.json) include the resulting entry changes.

A common cost and homogeneous eligibility across the larger set would be untenable for this seller. Nothing here identifies the analogous symmetry within the three selected items, the activation rate, marginal incentives or incidence response. At fixed current fit the penalty can have no effect, or increase filings while reducing objections. The missing observations are the simultaneous activation of different orders, the supplier's refusal or acceptance and whether a binding consequence follows. None can be recovered from the three production-coded denials alone.
