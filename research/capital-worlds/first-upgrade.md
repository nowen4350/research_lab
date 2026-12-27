# Both countries want the second upgrade. Who will release the first?

**A free, irreversible upgrade can be too valuable to release first.** In one trade model, both countries want to start when each improvement triples output. If the gain is fourfold, both wait. At twelvefold the US side wants to start again, and at twentyfold both do. There is no development bill and no uncertainty in this first experiment. Early abundance makes the seller's service cheaper, while the reward for finishing the pair comes later.

[Time, promises and outside buyers](sponsors.md) · [The competitive economy](terms.md) · [All scenarios](first-upgrade.json) · [Checks](#checks)

This is an existence result. The scale choices are deliberately large. A 99.9% drop in the cost of writing a program specifies **none** of the increases in useful service below. The comparison asks how people might react if a free design actually delivered them.

## The queue

Take two traded services, computation and machine work. They are distinct consumer goods in the [original two-service economy](terms.md#competitive-benchmark). The world has one unit of each. A user values quantities x,y at 2xy/(x+y). If one service expands to k while the other stays at one, its relative unit price falls to 1/k². World purchasing power rises from 1 to 2k/(1+k). A producer with shares s of the improved service and t of the other receives

    A(k) = 2k(s + kt)/(1+k)².     Baseline B = (s+t)/2.

Use the [two-country stock experiment](terms.md#a-us-and-china-stress-test). Map the US share of cumulative chip arrivals to its initial claim on computation, about 85.26%. Map its share of industrial robots to its claim on machine work, about 14.84%. China has the complementary shares. These ratios are proxies from the [end of 2025](execution.md#two-growing-stocks). They measure neither beneficial ownership nor available service. In particular, a chip at a location does not grant its government control over a design. The US and China labels identify the assigned shares throughout this exercise.

Add a single qualification queue. The US side alone can initiate the compute improvement. The Chinese side alone can initiate the machine improvement. Each one, once released, works for every producer of that service everywhere. The first release is instantaneous. It starts a clock of L periods until the other can follow. This could represent learning from real production or a shared qualification process. Waiting together does not start the clock. A partial release is initially impossible.

In each period before entry both know the stocks, price response, lag and payoff rule. They choose independently and simultaneously whether to start. One volunteer goes first. A fair draw chooses the order if both volunteer. Neither means another period at baseline. The order is public once chosen. During the lag, service owners initially sell all output competitively. Once the second technology is available it raises the second service to k too. Each country then gets kB indefinitely. The second party strictly prefers this to keeping its interim income in every positive-lag scenario tabulated. There is no discount on physical supply and no failure in the baseline. A common discount factor d applies to income each period.

These are strategic timing games. [Goeree, Holt and Smith](https://www.agora.group/_files/ugd/a4ac94_864593148f2849d9b5f1bb70a539294c.pdf#page=1) study the volunteer's dilemma. [Li](https://arxiv.org/pdf/2302.09427#page=1) studies delay with asymmetric private values, and [Morath](https://www.econstor.eu/bitstream/10419/46483/1/66018012X.pdf#page=3) studies information acquisition. Our payoffs are public and depend on world prices. No behavioral rate comes from those papers.

## A bounded interval of refusals

Normalize a stream by multiplying its discounted sum by 1−d. With q = d^L, the gain from leading relative to a permanent standstill is

    V = (1−q)[A(k)−B] + q(k−1)B.

The first term includes **all** interim income changes. The second is the present weight of the permanently larger economy. For k > 1 and s+t > 0, V has the sign of

    g(k) = qk² + [2q−(1−q)r]k + 1,     r = (s−3t)/(s+t).

For r > 0 there is some harmful first release exactly when **q < [r/(2+r)]²**. The proof writes 4(1+r)g(k) as the sum of (1−q)[rk−(r+2)]² and [q(r+2)²−r²] × (1+k)². If the second coefficient is negative, take k = 1 + 2/r. Otherwise every k is safe against stasis. If r ≤ 0, the initial price change alone cannot hurt the leader for k ≥ 1. For positive q the quadratic eventually turns upward. The technology can be sufficiently valuable to pay for its own transition.

Use d = 0.9 and L = 36. I chose these **after inspecting the switch**. The model has no mapping from a period to a month or a year. The tail has weight 2.253%. The two critical weights for some refusal are 2.861% and 2.891%. A lag of 34 is the first integer to pass below both.

| Common eventual multiplier k | US gain if first | China gain if first | Both willing individually? |
|---:|---:|---:|---|
| 2 | +2.137% | +2.105% | Yes |
| 3 | +0.901% | +0.853% | Yes |
| 4 | −0.307% | −0.366% | Neither |
| 6 | −1.564% | −1.638% | Neither |
| 10 | −1.028% | −1.119% | Neither |
| 11 | −0.542% | −0.637% | Neither |
| 12 | +0.031% | −0.067% | Only US |
| 20 | +6.368% | +6.249% | Yes |

Units are percent of **initial world income**, including the entire discounted future. The two columns are mutually exclusive orders. At fourfold, starting in either order adds 65.41% to world income in these units. The country that goes second captures more than that increase. The exact interval for **joint** refusal among all integer k ≥ 2 is 4 through 11. Lean checks the interval and both outside ranges without relying on the code's scan to 100.

## What makes this a conflict

If both parties lose by leading and gain by following, each can wait and at least preserve its baseline. Against a volunteer, waiting is better than risking first place in a lottery. Against a holdout, waiting avoids the loss. Both wait even though they could sign a mutually beneficial agreement with a small [conditional payment](sponsors.md). The disagreement concerns the terms and timing of transition.

Now permit nationally coordinated changes in the quantities sold, as in the [supply game](terms.md). Use the one-period supply equilibrium during each interim period. After both releases we select full, balanced sales. At fourfold the early producer can improve its terms by withholding part of its own service. US-first aggregate compute sales reach about 3.10 of four potential units. The China-first result for machine service is similar. No country can directly restrict its rival's own endowment in this comparison.

| Rule, fourfold, lag 36 | US lead gain | China lead gain | World gain if US first | World gain if China first |
|---|---:|---:|---:|---:|
| Full competitive supply | −0.307% | −0.366% | 65.41% | 65.41% |
| Strategic quantities | +0.237% | +0.176% | 56.81% | 56.84% |
| Partial public release | +4.910% | +4.885% | 27.35% | 27.22% |

A rule that makes the transition **less productive once started** can make either party willing to start. It does not ensure that anyone will start promptly. A transfer can preserve the larger physical gain. The ability to suppress sales, coordinate sellers and prevent profitable reuse elsewhere are strong assumptions. There is no conclusion here in favor of actual restrictions.

The last row changes another assumption. Let the initiator choose the first public multiplier up to k, starting the full clock regardless of how small the release is. Everyone uses that smaller improvement. The [income peak](../../proofs/ResearchLab/Economics/RealTerms.lean) is at s/(s−2t) when s > 2t, capped at k. At fourfold the interim choices are 1.534 and 1.530. Both exceed the leader's baseline income immediately. If the clock requires the full physical technology, this escape can disappear. If upgrades can happen simultaneously, the whole sequencing problem disappears.

## Will anyone actually start?

Write W for the gain when the **other** party leads. When 0 < V < W, either one can start while the other waits. Each such immediate arrangement is a stationary equilibrium if both are in this position. In addition there is an independent stationary lottery. If the other player volunteers with probability p each period, starting gives S = V + p(W−V)/2. Waiting and then playing the same mixed strategy gives pW + (1−p)dS. Thus the chance that makes this player indifferent solves

    [2V + p(W−V)] × (1−d+dp) − 2pW = 0.

The function is positive at zero, negative at one and convex, with one interior root. Use the US indifference equation to obtain **China's** probability and conversely. For strategic quantities the independent mixed equilibrium has a 0.0772% chance of some start per round, or about 1,295 idle rounds on average. Under partial release the corresponding values are 5.72% and 16.5. Both cases also admit immediate starts. These extreme differences warn against turning an equilibrium into a waiting-time prediction without evidence on coordination. No number in this table is a probability of military action.

## Where the answer breaks

At fourfold, shortening L from 36 to 35 restores positive competitive lead gains for both. Extending it to 37 eliminates both positive strategic gains. Increasing d to 0.95 with L = 36 makes competitive US and Chinese lead gains about 20.5% and 20.4% of initial world income. Of nine [low, central and high chip pairings](execution.md), competitive play at lag 36 leaves neither willing in four, one willing in two and both willing in three. National quantity coordination leaves either one or both willing in all nine. Partial release leaves both willing in all nine. These are sensitivity counts, with no probabilities attached.

**The fourfold illustration is especially sensitive to demand.** In the [same CES economy](terms.md#what-reverses-it), change only the elasticity of substitution between services. At 0.502 both still refuse. At 0.5025 only the US side wants to start. At 0.503 both have positive lead gains. The switch is wider at sixfold, where both still refuse at 0.51 and both would lead at 0.52. This exploratory grid uses the earlier price solver's income ratios in millionths. A separate demand calculation checks the signs of all 66 values without that rounding. Nothing here estimates an elasticity to this precision.

Independent invention abroad, a shared release calendar or a buyer able to guarantee compensation would also undermine a story about a durable standoff. [The next test](sponsors.md#what-would-count-as-evidence) separates these failures.

## Checks

Run `just verify-upgrade` to recompute the [scenario grid](first-upgrade.json) from the earlier public totals and run [the tests](test_first_upgrade.py). Run `just verify-upgrade-data .local` with the [three private PDFs](upgrade-evidence.json) at `.local/first-upgrade/work/` to verify nine passages too. The [program](first_upgrade.py) uses exact fractions and brackets both hazard roots before rounding. The current test suite also withholds the fleet age and employment data, then perturbs an earlier stock, the final stock and a chip estimate separately. Only the final stock and chip changes should affect this game. This additional dependency test postdates the archived ten-test run. The earlier [physical inputs](execution.md#checks) and [price game](hosts.md#checks) have separate replays. This is an exploratory model with no held-out success claim.

Run `just verify-proofs`. [FirstMove](../../proofs/ResearchLab/Economics/FirstMove.lean) proves `factor`, `reluctant`, `square`, `refusal_band` and `phased` using the earlier income function. It proves `decline`, `one_starts`, `indifferent`, `no_second_root`, `mix` and the [payment condition](sponsors.md). [UpgradeOrder](../../proofs/Studies/UpgradeOrder.lean) derives `shares`, `coefficients`, `central` and `integer_window` directly from the stock row. Its `opening` and `sensitivity` compare signs and counts from the rounded outputs. The [reader](../../proofs/CheckUpgrade.lean) matches 11 rows including both central endowments. The mixed probabilities, financial assumptions and sensitivity grids rely on the Python checks. The proofs do not certify the empirical mapping.

[Release upgrade-v1](../../releases/upgrade-v1.json) pins the competitive and strategic comparisons, three references and four checks. With the [restored archive](../../releases/), run `just replay upgrade-v1 upgrade`, `just replay upgrade-v1 upgrade-data`, `just replay upgrade-v1 knowledge` and `just replay upgrade-v1 cached-upgrade proofs/.lake/packages`.
