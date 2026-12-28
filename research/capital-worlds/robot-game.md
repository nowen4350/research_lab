# Robot forecasts and the price of knowing a rival bid

Two questions arise before using a bank forecast in a game. Do shipments account for the reported fleet? If a fleet is physically attainable, who has an incentive to deliver the last million?

**An accounting result.** In all four January 2024 Goldman scenarios, the 2035 fleet is too small to follow from a fixed fraction in use at each age, even allowing for rounding. **A separate strategic result.** In a hypothetical buyer market, a returning supplier will take a price below today's outside bid to preserve future orders. The value of finding out that bid changes with the physical starting point. The game uses no bank estimate of preferences or probabilities.

[Source records](robot-vintages.json) · [Computed results](robot-outlook.json) · [Original target and service assumptions](bipeds.md) · [Reproduce](#checks)

## Reconstructing a fleet

[Goldman Sachs, January 8, 2024, Exhibit 3, printed page 6](https://www.goldmansachs.com/pdfs/insights/pages/gs-research/global-automation-humanoid-robot-the-ai-accelerant/report.pdf#page=7) gives four revised annual shipment and stock paths for 2023–35 in thousands. The footnote assumes a five-year life cycle. If shipments enter immediately and each lasts exactly five years, the 2035 base should contain all 2031–35 shipments. Those total **3.927 million**. The table gives **3.007 million**.

| Scenario | Last five shipment cohorts | Reported 2035 stock | Minimum growth factor | Minimum unexplained difference under fixed age weights |
|---|---:|---:|---:|---:|
| Bear | 1,991,000 | 1,732,000 | 1.39 | 55,040 |
| Base | 3,927,000 | 3,007,000 | 1.39 | 140,850 |
| Bull | 17,042,000 | 14,966,000 | 1.48 | 495,060 |
| Blue sky | 30,158,000 | 26,923,000 | 1.49 | 830,730 |

A different recurrence comes close. Start with last year's stock, add this year's shipments, then subtract the **whole stock five years earlier**. In the base case, 2.291 + 1.378 − 0.662 = 3.007 million. Retiring only the 2030 shipment would subtract 0.256 million in that step. The stock recurrence matches 23 of the 32 displayed annual changes in 2028–35 exactly. Every residual is at most 1,000 machines in absolute value. This is a descriptive match discovered in the table. It does not establish the spreadsheet formula. Extending that rule to one shipment a year starting from zero gives stocks 1, 2, 3, 4, 5, 5, 4, 2, −1. It is unsafe as a general retirement rule.

### Allow any fixed age profile

Take the 2026–34 shipments and line them up with the 2027–35 shipments. Each pair compares the **same age** in two consecutive stocks. In the base case, even moving every later cell down 500 machines and every earlier cell up 500, each later shipment is at least 1.39 times its counterpart. Apply any one nonnegative weight per age to both histories. The weighted total has to grow by at least 1.39 as well. The weights can include a fixed lag or early failure and can vary freely by age.

Bound the contribution in 2034 of everything shipped through 2025 by the entire 2025 stock. This needs older units to have entered by 2025 or otherwise to respect that bound. Delayed entry from a large old backlog could invalidate it. Allow every one of those older survivors to vanish in 2035. At least 2,290,500 − 25,500 = 2,265,000 units in 2034 still have to come from the covered cohorts. At the same ages one year later they imply at least 3,148,350, against at most 3,007,500 reported after rounding. That leaves **140,850**. We allow a different profile for each scenario.

The [general proof](../../proofs/ResearchLab/Economics/AgeProfile.lean) gives `ResearchLab.AgeProfile.floor_bound` and `deficit`. The [applications](../../proofs/Studies/Humanoids.lean) give `Studies.Humanoids.base`, `bear`, `bull` and `blue`. Each states a lower bound on the extra adjustment needed to fit the table. Setting it to zero is impossible under the stated bounds. [Python](robot_outlook.py) derives the four sets of inputs and checks each theorem statement. Lean proves the implication for arbitrary real weights. The reading of the exhibit remains a human judgment.

A changing product mix, a change in activations or early retirements, or different shipment and stock populations could reconcile the table. Obtain a cohort roll-forward with gross activations and removals before using the gap as evidence about reliability. No actual robots are inferred to be missing.

## Dated comparisons

Keep the publication date, target year, population and measure together. Dates below identify public documents, which can restate earlier research. These selected vintages have no claim to completeness.

- **Global 2025 shipments.** The same Goldman exhibit compares a previous base of 10,000 with a revision to 20,000. The earlier issue date remains unresolved. [Omdia, December 2026](https://omdia.tech.informa.com/blogs/2026/dec/humanoid-robots--sensing-and-dexterity-as-key-enablers-of-commercial-scale) estimates about 15,000. At the displayed estimate the absolute errors tie at 5,000. Absolute log errors favor the revision, 0.288 versus 0.405. These are retrospective distances using the [lab loss functions](../leverage/forecast_scores.py). The category match and outcome precision are insufficient to score a winner.
- **US humanoids in 2050.** [Morgan Stanley, August 13, 2024](https://www.morganstanley.com/ideas/humanoid-robot-market-outlook-2024) projected 8 million working US humanoids by 2040 and 63 million by 2050. Its [May 14, 2025 article](https://www.morganstanley.com/insights/articles/humanoid-robot-market-5-trillion-by-2050) explicitly compares the earlier 63 million with 77.7 million in use in the US, a 23.3% increase. It gives China 302.3 million in 2050. The article does not isolate what changed in coverage, including household robots.
- **Global adoption.** [Morgan Stanley, January 18, 2026, page 41](https://www.morganstanley.com/content/dam/msdotcom/en/assets/pdfs/Research_Thematic-Lens.pdf#page=41) recaps global adoption of 0.9 million in 2030, 134 million in 2040 and 1,019 million in 2050. If the 2030 figure covers all that year's domestic biped acceptances in either market, granting that country the whole 900,000 still yields at most 89.6 million by 2040 under the [lab ramp](bipeds.md#a-deadline-we-can-prove). That conditional upper bound depends on definitions.
- **Model mix.** [UBS, June 20, 2025](https://www.ubs.com/global/en/investment-bank/insights-and-data/2025/is-the-world-ready-for-one-billion-robots.html) expects over half the models in 2030 to be non-bipedal. A model count cannot tell us the fraction of units sold on two legs.

### Grant a country every shipment

Treat Goldman's annual world shipment paths from 2030 through 2035 as hypothetical annual limits on one country's new acceptances. Assume every slot can supply a qualifying biped, no carryover or earlier inventory, no exports, at most doubling, at most 11 million a year, and ten years of service. From 2036 keep only the doubling and 11 million limits. The [earlier maximum-path result](../../proofs/Studies/Bipeds.lean) applies with these exogenous limits. Using the [existing ramp calculation](bipeds.py), maximum end-2040 survivors in millions are 33.833 bear, 45.195 base, 72.042 bull and **84.581 blue sky**. These hypothetical limits make 100 million infeasible for either country. Actual shipments can exceed a forecast. Faster qualification, higher later ceilings and previously stocked units can change the answer.

## A market for bid information

Start **outside** those shipment scenarios. Give a single national buyer two, three or four million accepted additions in 2030. At two million the only path to 100 million by 2040 under the same physical rules is 4, 8 and eight years of 11 million. One missed batch loses the target. At three million the unconstrained path reaches 105 million.

1. A data seller observes the starting rate. It quotes one fee for ten years of verified outside bids. The buyer knows if suppliers rotate annually or the same firm returns. The seller assigns each regime half the probability. Delivery costs zero. The buyer buys on a tie. The seller picks the lower fee on an equal revenue.
2. Every year the supplier privately draws an independent alternative job worth 1 or 4 with equal probability. A subscriber sees that draw before bidding. Otherwise the buyer must make a single offer for both types. It can pass or offer 0 through 5 in whole payoff units. A payment buys the last block of one million acceptances that year. Without it, annual output is one million below the attainable rate, floored at zero. Next year's rate is capped by twice actual output.
3. The supplier accepts or takes the other job. Each outcome is public. The buyer values each million at 3, pays only for accepted bids, and gets a 12-unit bonus for reaching 100 million. The supplier gets the bid or the alternative job. The same firm can return after either choice. All other continuation payoffs end on exit. Both sides are risk neutral with no discounting. Tied suppliers accept. Tied buyers prefer the lower bid, including passing.

All preferences, costs, batch size, information and type frequencies are invented. This extends the [private outside offer game](../leverage/shifting.md) and the [problem of payment after delivery](settlement.md) with a physical state. There is no promise of a future price. A supplier can accept less now because the buyer will want to pay again next year.

### What the buyer would pay

| 2030 additions | Supplier | Maximum fee | Chance of 100m without information | Mean fleet without → with information, millions |
|---|---|---:|---:|---:|
| 2m | New each year | 8.875 | 3.125% | 95.563 → 100 |
| 2m | Same | 2.000 | 100% | 100 → 100 |
| 3m | New each year | 2.596 | 100% | 100.865 → 100.865 |
| 3m | Same | 5.135 | 100% | 100.488 → 100.865 |
| 4m | New each year | 0.199 | 100% | 102.066 → 102.066 |
| 4m | Same | 2.934 | 100% | 102.066 → 102.066 |

At two million with a returning supplier, the first private bid is 3. The supplier with a 4-unit alternative expects 1.5 more in future payments if it accepts. Giving up 1 today is rational. With annual rotation that extra payoff goes to someone else. The buyer sometimes risks a rejection. Buying information can raise the chance of success by 96.875 percentage points while adding just **4.4375 million** expected machines. Remove the bonus and both regimes hit the exact target in only 2 of 1,024 private-bid sequences.

The seller charges 8.875 at two million, selling only to rotating buyers. At three million it earns slightly more by selling to both at 2.596 than selling only to repeat buyers at 5.135. At four million it charges 2.934 and sells only to repeat buyers. Here the benefit comes entirely through the payment bill in expectation. Small changes in who the seller believes will buy can change the middle result.

For a **fixed outside fee**, the ordering reverses between two and three million. We explored this after seeing the results. With fees strictly between 2.595703125 and 2.9345703125, only the rotating buyer subscribes at two million and only the repeat buyer at three million across all 16 tested combinations of bid increments (1, 1/2, 1/4, 1/16) and both tie rules for each party. A fee of 4 gives this reversal in only four settings. Neither interval is a market price estimate.

### How the games fit together

At each state the [solver](robot_game.py) returns the buyer's payoff, incumbent's payoff until exit, fleet and hit probability. If the firm returns with probability q, its acceptance threshold is the outside bid plus q times the difference between its continuation values after rejection and acceptance. The buyer compares passing with the first grid price that attracts each type. Higher prices attracting the same set only cost more. With disclosure average after optimizing separately for each observed type. Without it optimize one common offer against the average. The difference in buyer values gives a willingness to pay. A uniform-price seller needs to consider only zero and those reservation fees.

This constructs a sequentially rational policy for the stated information sets by backward induction. Year, last output and accumulated stock suffice within each regime because outside jobs are independent, supplier turnover is exogenous, only these ten cohorts survive and no private state persists. The seller makes no further moves. Persistent hidden costs, strategic reports or reputation would require carrying beliefs and incentives to reveal. They could reverse the result.

For each endpoint regime and information choice, a year has two draws and, per draw, a pass or six bids each followed by two responses. That gives 26¹⁰ possible terminal histories, including deviations. At a two-million start there are just **129 distinct nonterminal physical states** per solve and 1,024 on-policy draw sequences. [Independent tests](test_robot_game.py) evaluate full small trees and replay the policy on every draw sequence in the four main cases.

**Empirical test.** Compare the same supplier's early accepted prices against verifiable competing bids when renewal is possible versus contractually ruled out. Record losing offers, later awards, annual acceptances and whether a target still has slack. Selection of unusually capable firms into longer contracts could mimic the result. Seek an externally imposed change in renewal eligibility before inferring a cause. No matched US–China sample is in hand.

## When the buyer chooses its starting rate

Now let the buyer pay a public cost K to increase its 2030 rate from two to three million before the data seller quotes a fee. The seller observes the rate and knows K. Only the buyer initially knows which supplier regime it faces. Both sides know that annual rotation and a continuing partnership are equally likely. The seller can now mix between equally profitable fees. Keep the other tie rules. We explored this extension after seeing the continuation values.

**A subsidy can change the price distribution without changing expansion.** For whole-unit procurement bids the following is a perfect Bayesian equilibrium in the open interval 18.5390625 < K < 25.4140625. It uses the annual game above unchanged.

| Expansion cost K | Expansion among rotating buyers | Expansion among all buyers | Chance of low fee at two million |
|---|---:|---:|---:|
| 24 | 70.91% | 35.45% | 20.57% |
| 22 | 70.91% | 35.45% | 49.66% |
| 20 | 70.91% | 35.45% | 78.75% |

**Why pure choices fail.** With a two-million rate, the rotating buyer can earn 278.125 if charged 8.875 for the data or 285 if charged 2. A continuing buyer earns 285 at either fee. At three million the rotating buyer earns 303.5390625 before K at either relevant fee. The continuing buyer can do no better than that. The seller will never choose a price below the lower of the two reservation fees because both types would still subscribe at that lower fee.

So a continuing buyer strictly prefers two million throughout the interval. If every rotating buyer also stayed there, the seller would charge 8.875, tempting rotation buyers to expand. If they all expanded, the seller would infer that small buyers always have a continuing supplier and charge them 2. A rotating buyer could then earn more by staying small. Treating the seller's prior as unchanged after expansion misses this deviation.

**How the probabilities arise.** After small scale, revenue is 2 from selling to both types or 8.875 times the posterior probability of rotation. Indifference pins that posterior at 16/71. With equal prior odds and every continuing buyer staying small, a fraction 16/55 of rotating buyers must also stay small. The remaining 39/55 expand. After expansion the seller infers rotation and charges 1329/512. Both observed scales occur on the equilibrium path.

To keep the rotating buyer indifferent, the chance of a low quote at small scale must be (25.4140625 − K) / 6.875. A lower expansion cost raises that chance. The provider responds to the stronger alternative by offering a discount more often. A different bid grid changes the expansion rate. For half-unit bids it becomes 47/59 among rotating buyers. The numerical level also depends on prior odds.

**A test that could overturn this mechanism.** Check whether the party selling information sees scale before quoting and can infer the buyer's supplier relationships from other records. If relationships are already observable, the seller extracts each type's full willingness to pay. At K = 22 every rotating buyer then expands and every continuing buyer stays small, giving 50% expansion. Posted fees, competing vendors, unverifiable data, hard budgets or persistent private productivity require a new game. None of these percentages is an estimate of national investment.

Run `just verify-scale-signal` for the [equilibrium calculation](scale_signal.py) and [three tests](test_scale_signal.py). They reconstruct beliefs and check every player's deviations at both observed scales over 84 combinations of cost, prior and price grid. Outside the strict mixing region the routine declines to extrapolate. [Release scale-signal-v1](../../releases/scale-signal-v1.json) replays from Git with `just replay scale-signal-v1 scale-signal`.

## Checks

Run `just verify-robot-game` from Git for the saved summaries, Lean parameter check, backward induction and eight tests. Run `just verify-robot-game-data .local` to regenerate the summaries from seven private records under `.local/nested/v1/`. These include five complete documents, a hand transcription checked against the pinned image and a short web excerpt after a 403 from Omdia. The checks verify digests and 19 anchors. A person must recheck transcription against the exhibit. Run `just verify-proofs` for the Lean audit and [declarations](../../proofs/CheckHumanoids.lean). Lean covers the stock inequality and earlier physical bound. Python solves the strategic game.

Exploratory, December 27, 2026 US Central. Local `lab-papers search` used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, all years, abstracts, newest first. `"extensive form" "subgame" "public" information` at limit four found arXiv:2206.09161 and 2201.10377 on team games. `"humanoid" "Goldman Sachs" forecast` at limit three returned zero. Neither search supplied procurement parameters. Primary bank publications fill the forecast gap.

[Release robot-game-v1](../../releases/robot-game-v1.json) preserves the seven inputs. Run `just replay robot-game-v1 robot-game`, `just replay robot-game-v1 robot-game-data` or `just replay robot-game-v1 knowledge` against that revision.
