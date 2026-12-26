# Production, income and the power to refuse

[Study guide](README.md) · [Earlier capacity model](../productive-capacity/expansion.md) · [Payments and owners](../constraint-tests/ownership.md) · [Original pressure game](../leverage/pressure.md)

**A common improvement can raise a producer's share of physical output, lower its share of operating income and remove its ability to obtain a concession.** The three conclusions can hold together even if the rival remains a much smaller producer. Here is a constructive example and the general test behind each step.

## When equipment changes shares

Use one period, one product and accepted units. Each team has enough demand. It can prepare work for `s` units, rising to `t > s > 0` under cheaper software. The old and new limits refer to usable work after review and rework. Site A has `a` teams and `x` compatible physical slots per team. Site B has `b` and `y`. Teams and the initial capacities are positive. Work is evenly divisible across identical teams within each site. No extra equipment can arrive during this first comparison.

Then A can deliver `a min(x,s)` initially and `a min(x,t)` later. B has the same rule with its own team and slot counts. With unchanged demand acceptance and identical software access,

**A gains share if and only if `s < x`, `y < t` and `y < x`.**

A must have room initially, B must be constrained afterward, and A must have more physical capacity per team. Comparing just the counts of teams or the countries’ total equipment misses the result. Two initially software-limited firms both still software-limited after the upgrade keep the same shares. So do firms already fully constrained by equipment. For unequal gains `u,v` from initial outputs `A,B`, the direct check is `B u > A v`. The denominators must be positive.

This result requires a real throughput channel. If code is cheaper and the same time, parts, operators and approvals are still binding, the maintained increase from `s` to `t` has failed. See the [task and service calculation](../continuity/README.md) and the [matched stage example](factories.md).

## Allow a new line

For arbitrary initial quantities `A,B` and later A quantity `C`, B must deliver more than `C B / A` to reverse the direction of A's share gain. With integer units, **both** B's physical ceiling and its software limit must exceed `floor(C B / A)`. The new line counts at acceptance, even if the plant was finished much earlier.

Take 20 teams at A with ten slots per team and ten at B with six slots each. Instructions per team go from 5 to 15. B can bring `n` extra slots into service shared across its teams after the change. Hold A at 200. B now does `min(60+n,150)`.

| Situation | A units | B units | A share | A operating income | B operating income |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial | 100 | 50 | 66.67% | 300 | 150 |
| Common improvement | 200 | 60 | 76.92% | 200 | 180 |
| Six extra slots at B | 200 | 66 | 75.19% | 200 | 198 |
| Forty extra slots | 200 | 100 | 66.67% | 200 | 300 |
| Forty-one extra slots | 200 | 101 | 66.45% | 200 | 303 |

For the last two columns alone, use distinct contracts. The unit contribution margin at A goes from 3 to 1. B keeps 3. There is no separate change in fixed charges in this illustration. That gives a counterexample even before valuing equity. In general a gain of `u` units increases operating income exactly when

`u × new margin > A × (old margin − new margin) + change in fixed charges`.

At A the new margin must exceed 1.5 to beat its initial operating income with those quantities and charges. A fall in margins need not follow from automation. Count any retained saving in the new margin. Include the cost of the new line, licensing and financing before interpreting the calculation as net investment income. For an owner with fixed fractions `f,g` of A and B, weight the two income changes by `f,g` and add them. Transfers across borders, changes in ownership, royalties and consumer savings require separate accounts. The [corporate case](contracts.md) shows why dating ownership matters.

## An order for 67

Suppose a dispute would remove all supply from A. B can direct all accepted capacity to a priority order of 67 units. This strong assumption puts the opportunity cost of redirecting other orders outside the example. Let `z = max(0,67 − B output)`. No other stocks, suppliers or losses enter. A sender and receiver have the following hypothetical incentives, with units comparable only within one player's choices.

- The receiver gains 4 for continuing its policy. A dispute costs 1 either way and another `z` if prolonged.
- The sender pays 3 to start. A concession is worth 6. Prolonging after concession costs 1. Prolonging against resistance brings `2 + floor(z/2)` extra. That particular function is a scenario chosen to recover the earlier model's two endpoint games.
- Work backward. The sender stops on indifference and stays out on an entry tie. The receiver holds its policy on a tie.

| Extra accepted slots at B | Shortfall | What happens | Receiver payoff |
| --- | ---: | --- | ---: |
| 0 to 2 | 7 to 5 | Sender enters. Receiver concedes. Sender stops. | −1 |
| 3 | 4 | Sender enters. Receiver resists. Sender continues. | −1 |
| 4 or more | At most 3 | Sender stays out. Receiver keeps its policy. | 4 |

The threshold to refuse is three. The receiver's payoff is unchanged at that point. Adding the fourth unit deters the attempt. At forty the original physical share is restored. At forty-one A's share falls below its initial share. The comparison is across possible post-upgrade backups. The income example describes ordinary production before disruption. The governments' utilities do not include the two producers' ordinary profits.

In the [liquidity example](timing.md), a six-slot line either qualifies or closes. At weight 0.7 the minimum commitment is 4. If it closes, the sender obtains a concession. If it survives, the sender stays out. A gains production share in either case. This joins the two games at their actual continuation payoffs. The [competing projects](offers.md) are an alternative procurement model. Adding their fees again would double-count a choice.

## When both can happen

The thresholds need not be guessed country by country. Work backward from a proposed order and ask which ranges could support the conclusion.

Let `D` be the disputed order and `y` the smaller producer's independently usable quantity. The avoidable shortage is `z = max(0,D−y)`. Suppose each missing unit costs `p > 0`, the policy is worth `v`, and the sender values a concession more than its entry cost. It would always continue against resistance once in the dispute and stop after concession. The receiver retains its policy on a tie. Then **refusal is feasible exactly when `y ≥ D − floor(v/p)`**. Any loss common to both policies drops out.

Entry may still be worthwhile. Suppose the sender's extra return from prolonging against resistance is no larger than its entry cost exactly when the shortage is at most `t`. With entry ties going to peace, define `r = min(floor(v/p),t)`. Deterrence requires `y ≥ D − r`. If the sender might start for some other reason even at full coverage, the cutoff assumption fails. A reader who cannot justify it should keep only the physical calculation.

Take the initial outputs `A,B` and A's new output `C`, all positive integers. B can deliver any integer between a minimum `L` and an upper limit `U`. The two outcomes **A gains physical share and the buyer deters pressure** coexist exactly on this inclusive interval.

`max(L, D−r) ≤ y ≤ min(U, floor((CB−1)/A))`

The subtraction of one excludes a share tie. If the left endpoint exceeds the right one, the two outcomes cannot coexist. With indivisible plant sizes, intersect this interval with actually reachable outputs. If the buyer can draw only part of B's sales, put the accessible quantity in the left-hand test. The right-hand test still uses total output.

In the example, `L=60`, `U=150` and `r=3`. For a 67-unit order both outcomes hold from **64 through 99**. A 102-unit order leaves only 99. At 103 there is no overlap. This last case is a direct counterexample to generalizing from small orders.

Even if the effective tolerance is only known to be somewhere from zero through four, 67–99 works for **every** tolerance in that range. With 63–66 units the answer depends on the tolerance. The six-unit line above brings B to 66. It can deter pressure under the specified game but fails a requirement for full physical replacement. With 62 units or fewer, pressure begins for every tolerance in the range. The uncertainty band assumes a threshold exists. No probability distribution has been imposed.

The [general proof](../../proofs/ResearchLab/Economics/Refusal.lean) uses `refuse`, `no_start`, `deter`, `bounds`, `range_iff` and `exists_iff`. [CapitalShift](../../proofs/Studies/CapitalShift.lean) verifies `same_contest`, `safe_order`, `region`, `joint_possible` and `uncertain`. The [independent solver](bargain.py) checks the interval against 14,651 backward decisions, every order from 0 through 160 and every B quantity from 60 through 150.

## How to test it

Lock one product and buyer, the baseline orders each team could serve, the software change, capacity by stage, required qualifications, rejection rates, recovery deadlines and ownership before and after the change. Count compatible units delivered to that buyer and obligations displaced elsewhere. Recompute with entry and with no entry on the same orders. Record earned margins, return of capital, grant incidence and final owners separately. If some stages share tools or suppliers across sites, require a simultaneous schedule.

A first test could reject the symmetric throughput rule even before a political test. If A has no spare slots, no demand change and no additions, yet more output is accepted, find the changed yield, rework or missed resource. A national extrapolation requires comparable products, adoption, demand, contracts and deadlines in both countries. The [pilot](permits.md) only addresses the allocation of physical work across license groups.

For political evidence, record an independently documented demand, a response and a costly implementation or withdrawal. Obtain a measure of the sender's prior willingness to initiate. A large import share cannot identify the two governments’ continuation values. The opposite hypothesis, cheaper coordination making substitution easier, remains live.

## Proofs

[CapitalLead](../../proofs/ResearchLab/Economics/CapitalLead.lean) proves `route`, `relative`, `share_iff`, `overtake`, `operating` and `owner`. [StageShare](../../proofs/ResearchLab/Economics/StageShare.lean) supplies `share` and `uniform`. The latter is a cross product identity even at zero. A share interpretation requires positive totals. [CapitalShift](../../proofs/Studies/CapitalShift.lean) proves `common`, `catch_up`, `income`, `concession`, `pressure`, `margin` and `support` for the stated game. The [JSON checks](../../proofs/CheckAdvantage.lean) equate the two endpoints with the [qualification model](../../proofs/Studies/Survival.lean). [Python](bargain.py) independently solves every integer addition through B's remaining 90 units of software capacity. Run [both checks](README.md#replay).
