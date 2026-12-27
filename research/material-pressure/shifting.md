# When can faster software expose a third party to pressure?

**The seller can prefer an order that leaves a customer just short of independence.** In this example 15 devices preserve the seller's future leverage. A larger sale of 36 would avoid a resource dispute and more than double combined gains. The two countries could accept the larger deal, but the seller prefers to offer 15. A guarantee that merely keeps the seller from walking away can miss the point.

This is a solved possibility, with a US-like supplier, a China-like buyer and an independent resource holder. The legal inspiration is the [chip example](license_demand.md). The remaining inputs are scenario choices. There is no estimate of a country's intent, the likelihood of invasion or a device count that delivers strategic autonomy.

## What changes with trade?

The comparison is with **the same world after refusal**. If the buyer will achieve the threshold anyway, the seller loses no additional claim by delivering. An impressive industrial capability level alone says little about that difference.

[Fearon](https://gamef21.classes.ryansafner.com/readings/Fearon-1995.pdf#page=4) separates private information and commitment. [Powell](https://slantchev.ucsd.edu/courses/ps143a/readings/Powell%20-%20War%20as%20a%20Commitment%20Problem.pdf#page=15) compares a power shift to a bargaining surplus. [Benson, Dong and Smith](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/CA2FED81061A7CD01373B15AEC3D2940/S0020818326101519a.pdf/div-class-title-the-dependence-dilemma-engagement-vulnerability-and-the-politics-of-derisking-div.pdf#page=1) model both the value of engagement and restricting it to limit future dependence. [Skaperdas and Syropoulos](https://sites.socsci.uci.edu/~sskaperd/Stergios-Costas%28AER01%29.pdf#page=2) study how resource prices affect the cost of contests. [Drezner](https://web.stanford.edu/class/ips216/Readings/drezner_00.pdf#page=12) examines problems with collective enforcement. Our added question concerns the interaction of a dated supply ceiling, an all-or-nothing outside option and which party actually chooses a quantity. The papers motivate mechanisms. They supply none of our parameter values.

## Sequence and payoffs

All players know the common productivity multiplier z ≥ 1, stocks, prices and rules before bargaining. They maximize expected present value. One order, enforceable shipment and payment, no hidden preorders or later top-up. The same productive service might represent use of a substitute material, inspection capacity or a process redesign. Building and running the substitute still takes equipment.

1. **Order space.** A stock of 120 identical devices covers 108 fixed US tasks. US use can be fractional in the aggregate. The export order q is an integer, between zero and the floor of min(54/z, 120 − 108/z). This is the [prior-delivery scenario](license_demand.md#one-homogeneous-class) with no opening balance or late orders. All other approvals and demand assumed sufficient here.
2. **Offer.** Commercial benefits before the transfer are 0.45q to the supplier and 5.35q to the buyer. An immediate, enforceable payment from buyer to supplier cannot exceed 2q. Extra present value B can be transferred only when secured. An unsecured promise pays zero since the payer gains nothing by keeping it later. The caps are assumptions about transferable value. Changing them is a central test.
3. **Independence.** The buyer has 12 own devices. If z(12+q) ≥ 42, a future claim worth 90 shifts from supplier to buyer and the resource holder is left alone. The transferred claim is separate from recurring commercial gains. The all-or-nothing boundary makes an otherwise smooth comparison discontinuous.
4. **Alternative after a short order.** The buyer can wait, take a voluntary purchase option if available or initiate a binding commercial contest over access. Filing costs 13/z whether the holder concedes or contests. Filing commits the parties to resolution. With resistance, a chosen one-in-ten chance moves the 90 claim. The holder values its own retained access at 10 and pays 2 to resist. Losing for certain costs 10, while resisting costs 3 in expectation. It resists. The buyer files only when 9 − 13/z beats both zero and any alternative net payoff. A voluntary purchase at a posted price of 20 delivers the claim and avoids the filing. This price is an additional scenario. A claim is a distributional payoff between the main parties. Holder losses and filing costs are separate.
5. **Choices.** Each party may refuse and take the q = 0 continuation. First use the highest *combined* gain among acceptable offers as a coordination benchmark. Then give the supplier or buyer the sole right to propose one acceptable order and payment. Assume acceptance at equality, larger quantities on proposer ties, resistance on a holder tie, and the peaceful alternative on a filing tie. The holder cannot join the first contract.

These are strong choices. A government is treated as a single decision maker, the seller can limit quantities and the claim is not divisible. No policy conclusion follows without checking that physical, political and contractual link. The [sanctions tests](coercion.md) caution against assigning payoffs from a sector’s import dependence.

## The price of consent

Write u and v for the two gains **before** transfers relative to refusal, including changed continuations. For nonnegative cash room c and secured room B, the exact interval of acceptable total payment is

```text
max(0, −u) ≤ payment ≤ min(v, c+B).
```

The seller can obtain at most min(u+v, u+c+B). To beat an alternative offer worth A ≥ 0 to it, the joint gain must reach A and B must reach A−u−c, with the buyer willing at zero transfer. [AccessDeal](../../proofs/ResearchLab/Economics/AccessDeal.lean) proves existence, necessity, the maximum and the alternative-offer threshold. Any common transfer of future rents cancels in the joint gain. It can still defeat consent.

At z = 1.5 a 36-unit order is possible. Without a credible fallback, the seller requires 90 − 0.45 × 36 = 73.8. Payment room is 72. Even a combined gain of 208.8 would not secure this order. With filing available, the seller already expects to lose 9 after refusal. The extra loss from delivery falls to 81. A payment between 64.8 and 72 suffices. A more credible option to contest can make the contest unnecessary. The buyer proposing 36 has an incentive to make exactly that offer.

Here is the catch. At 15 units the buyer remains dependent and the seller can keep 36.75 in incremental payoff. At 36 it can keep only 7.2. The seller therefore offers 15. A bilateral press statement need not reveal this constraint.

## An interval of actual disputes

With a common improvement, filing is profitable and domestic capacity insufficient precisely when **13/9 < z < 7/2**. Inside that interval, the price cap lets the seller accept an independence-conferring order only for q ≥ 34, since (2 + 0.45)q must cover 81. The export ceiling admits such an order only up to z = 27/17. On that lower interval, 34 also clears both the physical stock and the buyer’s service threshold.

| Common multiplier | Supply ceiling | Mutually acceptable quantities | Joint choice | Seller chooses | Buyer chooses |
|---:|---:|---|---|---|---|
| 1 | 12 | 0–12 | 12, wait | 12, wait | 12, wait |
| 1.35 | 40 | 0–19 or 37–40 | 40, ready | 19, wait | 40, ready |
| 1.5 | 36 | 0–15 or 34–36 | 36, ready | 15, contest | 36, ready |
| 27/17 | 34 | 0–14 or 34 | 34, ready | 14, contest | 34, ready |
| 1.6 | 33 | 0–14 | 14, contest | 14, contest | 14, contest |
| 2 | 27 | 0–8 | 8, contest | 8, contest | 8, contest |
| 3 | 18 | 0–1 | 1, contest | 1, contest | 1, contest |
| 3.5 | 15 | 0–15 | 15, ready | 15, ready | 15, ready |

A feasible full order beats every smaller incomplete order on the joint objective. When there is such an order in the filing interval the seller can always earn more at 14 than on *any* full order. Thus actual contests occur on **(27/17, 7/2)** under joint choice and **(13/9, 7/2)** with the seller proposing. For the latter comparison 14 is a witness, not always the seller's optimal amount.

[CrisisWindow](../../proofs/Studies/CrisisWindow.lean) proves the link to the physical bound, trigger, 34-unit floor and two windows conditional on the stated payoffs. The buyer comparison is checked by enumeration. The positive relationship between cheaper code and pressure ends when even the buyer's original equipment suffices. The intervals describe service per device. They cannot be read as dates, elasticities or a forecast of escalation.

## A guarantee for which decision?

At 1.6 the seller can supply 33 devices but only 14 are sold. All quantities from 15 to 33 would transfer the claim. The seller's best alternative at 14 is 34.30. At 33 it falls short of breaking even by 0.15. The [proof of the three thresholds](../../proofs/Studies/CrisisWindow.lean) and [tests](test_shifting.py) distinguish three objectives.

| Required extra secured payment room | What it accomplishes |
|---:|---|
| 0.15 | Makes 33 acceptable against refusal. Half enforceability at the same face value fails. |
| 34.45 | Makes 33 as attractive as 14 if available only for the completed service. |
| 81.35 | Makes 33 as attractive if every positive order gets access. The seller can now also extract up to the entire 81.20 joint gain on 14. |

These are limits on feasible transfers. The payment is negotiated. At exact equality the tie rule matters. With a 0.05 reduction in either of the last two amounts the seller still chooses 14. A contract that depends on completed service also requires verifiability. If the supplier cannot observe it, the conditional comparison overstates what is attainable.

## Tests that change the story

- **No spillover to filing costs.** Holding litigation or administrative costs fixed at 13 eliminates contests across the 301 common-productivity grid points. The buyer can still fall short. If only the buyer improves, a contest starts earlier on the grid than with joint improvement. The two effects require distinct measurements.
- **Actual supply.** At 1.6 doubling total stock to 240 leaves the 33 ceiling and 14-unit outcome unchanged. A wider immediate transfer limit of 3 per unit admits 33 at this point. It shifts the first contest on the grid from 1.59 to 2.26. The grid step is 0.01 and ends at 4.
- **Third-party options.** With an optional sale at 20, the holder can supply voluntarily when the order is small. The buyer can credibly get the claim anyway. The 301 joint comparisons contain no contests. Raising the holder’s resistance cost to 10 also eliminates recorded contests, but some small orders now lead to coerced concessions. Counting only observed resistance would conflate these cases.
- **What would settle it.** Before applying these results, look for a grade-specific order book, a dated minimum service requirement, actual substitute qualification with and without trade, who sets quantities, feasible compensation and a refused alternative. If access can be accumulated over repeated small orders, if independent supply arrives anyway, or if ordinary prices move without the assumed caps, redo the game. Any of those changes may erase the discontinuity.

[Exact game](shifting.py) · [counterfactuals](shifting.json) · [evidence](bargain-evidence.json) · [lineage](../../frontier/lineage/bargain.json) · [physical participation under a cutoff](../capital-worlds/exit.md)
