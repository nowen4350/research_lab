# Who can break the standoff?

**The country benefiting early can pay the other to release first. A third country can sometimes do the same.** Dividing the same outside interest among several owners can make joint financing essential. These are conditional contracts with complete information. No country has been observed making the offers below.

[Timing game](first-upgrade.md) · [Calculations](first-upgrade.json) · [Checks](first-upgrade.md#checks)

## A small, verifiable payment

Use the [fourfold case](first-upgrade.md#a-bounded-interval-of-refusals), 36 periods and d = 0.9. Take full competitive sales. The US side loses 0.003070 and the China side loses 0.003665 if first, each in discounted units of initial world income. Compare a binding agreement on order with no start. Let V be the leader's gain and F the **same order's** follower gain. An enforceable transfer z to the leader works if

    −V ≤ z ≤ min(F, funding limit).

When V is negative, this is feasible exactly when total gains are nonnegative and the funding limit reaches −V. [FirstMove.payment](../../proofs/ResearchLab/Economics/FirstMove.lean) proves this condition. The contract must actually **start** the project and forbid double billing. A promise paid after an irreversible release and a price paid before delivery without recourse need their own enforcement arguments. See the [repeated settlement game](settlement.md).

A payment of 4% of **one period's** baseline world income, settled at the first release, has normalized value (1−0.9) × 0.04 = 0.004. The US-first leader then gains 0.000930 or the China-first leader gains 0.000335. The follower gains more than 0.65 in either order. Selection of the order is consequential and the two governments may each prefer the other to be chosen. An assignment and payment conditional on verified release can satisfy participation while retaining all the competitive output. A lottery without commitment can be refused after the order is known.

## Outside owners

Replace purely bilateral claims by giving passive investors in third countries a common 10% share of receipts on **both** services, before and after the change. Reduce each original party's holdings proportionally. The production rights stay where they were. Prices and total output do not change because preferences are common. Focus on the competitive case, so there is no change to a strategic producer's pricing incentives to model.

Each leader now needs only 90% of its original compensation. Outsiders gain 10% of the world improvement. Suppose they can pledge only their **first period's incremental gain** and can settle against verified release. They may be better off over a lifetime and still lack cash on day one. The group can pay (1−0.9) × 0.1 × (1.6−1) = 0.006 in normalized units.

| Equal outside owners | One owner's spending limit | Can one cover US first? | Can one cover China first? |
|---:|---:|:---:|:---:|
| 1 | 0.006 | Yes | Yes |
| 2 | 0.003 | Yes | No |
| 3 | 0.002 | No | No |
| 10 | 0.0006 | No | No |

The two needs are about 0.002763 and 0.003298. Two investors can finance either order together. **One of those two can finance only the US-first order.** The result reverses with sufficiently different claims, a looser borrowing limit or a different time to completion. This is a cash constraint, independent of whether the total outside interest favors the project over its lifetime.

For a specific coordination test, make simultaneous conditional pledges to a fixed-order fund. Return all money unless the minimum is met. Give no contributor a special claim on the resulting technology. With three equal owners, no one can fund either order alone. Zero contributions are a Nash equilibrium. Pledging exactly a third each is also an equilibrium. A reduction cancels the gain, a larger payment creates no additional output, and the lifetime gain of 0.02180 per owner exceeds the required pledge. Binding contracts, return of unsuccessful pledges and the absence of an alternative fund matter. Outside ownership by itself cannot select the outcome.

## The mean delay gets the answer wrong

Assume the time to qualify the second service is drawn **after** the irreversible start, with equal chances of 30 and 42 periods. No player gets an earlier signal or can change the draw. Its mean is still 36. The correct tail weight is the average of 0.9³⁰ and 0.9⁴², or 2.718%, above the 2.253% weight at the mean. Shorter waits move income forward by more than longer waits push it back in present value.

| Competitive supply | US gain if first | China gain if first |
|---|---:|---:|
| Known lag of 36 | −0.307% | −0.366% |
| Equal chance of 30 or 42 | +0.409% | +0.349% |

Again these are gains relative to stasis in units of initial world income. The result uses linear evaluation of discounted home income, an unchanged first-release state until completion and independent timing. If waiting is costly for another reason, variance can hurt.

One way a relationship can fail is that the second release never becomes available. Hold the first stage permanently in that event, with no further costs or recovery. For a failure probability f independent of the lag, replace q by (1−f)E[d^L]. A disadvantaged leader with interim income A < B needs weight at least (B−A)/(4B−A). In the random-delay competitive example, an 8.35% failure chance removes the China-first incentive and 9.79% removes both. The unrounded cutoffs are approximately 8.348% and 9.781%. At constant 36 and strategic quantities the cutoffs are 5.11% and 6.87%. The [calculator](first_upgrade.py) keeps negative tolerances to show where success with certainty is insufficient.

These are failure **thresholds**. A self-interested second mover in the baseline wants to finish. An unfounded assertion that it will instead renege would change the game. A veto by another actor, physical failure or a new objective would require evidence. In particular, a private announcement of willingness is weaker than a contract whose performance both sides can verify.

## What would count as evidence

Take one program affecting a traded service and a documented, separately timed complementary investment. Establish who could actually start it, which party purchases from which other party, and who owns the cash flows. Look for a public quote or escrow **before** each irreversible release. Compare preannounced release dates with actual dates, partial releases, competitor entry, delivered quantities and price per accepted job. Include projects that fail and bids sellers refuse.

The model predicts different behavior under two interventions. A guaranteed earlier completion improves both first-mover payoffs when completion is better than waiting. A subsidy paid solely for producing another costless copy need not change the price loss. If rival providers could have released independently throughout, or if both services already scale together, drop the common queue. If the producer's receipts increase enough as its unit price falls, recheck demand elasticity before attributing delay to a trade dispute.

The [historical threat test](../material-pressure/coercion.md#when-a-level-shift-passes-the-test) is a warning. In 20 recorded China-to-US threats, the cost ranking did not differentiate cases within the comparison cells. In the reverse direction five cases provided the variation and the ranking was harmful. The [geographic conflict test](../material-pressure/risk.md) likewise requires evidence beyond material exposure. A time-sensitive physical constraint may create a reason for funding, negotiation or export controls. These results do not establish an increased probability of armed conflict.
