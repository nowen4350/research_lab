# When does a supply report change the order?

**One accurate count is enough to maximize the chance of completing the order. Which count you get matters if you care how many units go missing.** In this hypothetical million-unit order, learning steel availability alone leaves about five units unbuilt on average. Learning copper alone leaves about twenty. Both reports give the same chance of delivering every unit.

Run `just verify-commitment` from Git. It reconstructs the three tables below from the [executable decisions](order_commitment.py) and checks the published wording in the tables. The [exact numbers](commitment.json) include fractions for each question. These exercises reuse two reference bills and a hypothetical audit. There is no observed factory forecast.

## Decisions

The buyer has one million slots for two interchangeable designs. In the first table, the buyer maximizes the probability that **every unit** fits the metal budgets. The column says what is known before assigning slots to designs. A fixed mix sees neither count. Each other column receives an accurate report at no cost. The buyer optimizes separately for each stated pairing of the two counts.

| Pairing | Fixed mix | Copper known | Steel known | Both known |
| --- | ---: | ---: | ---: | ---: |
| Independent | 82.97% | 97.26% | 97.26% | 97.26% |
| Equal | 88.54% | 88.54% | 88.54% | 88.54% |
| Opposite | 82.25% | 100.00% | 100.00% | 100.00% |
| Least favorable | 82.25% | 82.25% | 82.25% | 82.25% |

| Expected units unbuilt | Fixed mix | Copper known | Steel known | Both known |
| --- | ---: | ---: | ---: | ---: |
| Independent | 57.36 | 20.48 | 5.38 | 4.69 |

| One possible extra lot in the report | Complete orders under independence |
| --- | ---: |
| Trust the report | 64.71% |
| Allow for one extra lot | 95.56% |

The second table minimizes expected missing units. After the assignment the factory learns both counts and may cancel any slots, with no design changes. The third table returns to complete orders but lets the sender overstate copper by one lot. It reports guarantees against that choice. Each table requires its own decision rule.

[Material inputs](materials.md#feasibility-of-the-additional-order) are 6.4 billion grams of copper and 10 billion grams of steel plus K one-tonne copper and J seven-tonne steel lots. A uses 6,070 and 12,480 grams per unit, B uses 6,790 and 7,230. Embedded wire stays outside this purchasing constraint. Other inputs, demand and production capacity are assumed sufficient. The [audit](posterior.md#physical-stocks) uses 20 lots per metal, uniform prior on the qualified count and two passes among four randomly inspected without replacement. Each count has weight C(k,2) C(20−k,2) on 2 through 18 with sum W = 20,349. Equal means J = K and opposite means J = 20−K. The last row uses the [joint table that minimizes feasibility](fast-posterior.md#what-a-linear-program-adds). All four have identical individual distributions.

## A question that can run

In each possible state s = (K,J), ask whether plan a completes the order. That is a proposition. Assign loss 0 on success and 1 on failure. With normalized weights its expected loss is the probability of a miss. With a quantity loss the very same calculation returns units. The [general risk function](../../proofs/ResearchLab/Information.lean) and the [decision program](order_commitment.py) use

```text
risk(rule) = sum over states s of weight(s) × loss(s, rule(signal(s)))
```

A fixed rule sees the same empty signal everywhere. An informed rule sees only its column's counts. The program groups states by signal **before** minimizing weighted loss over actions within each group. Minimizing in each state first would let the fixed buyer see the future. Even the correct worst-case number cannot catch that swap. Check a row where the answers differ as well as one where they agree.

For larger problems, freeze a rule before scoring it on fresh joint draws. Monte Carlo estimates the same sum. A solver can search for a rule or a counterexample, then a proof or independent calculation can check the bound it claims. Neither a proof nor a narrow sampling interval establishes the input distribution.

## One report

All application theorems below are in [Studies.CoolingMix](../../proofs/Studies/CoolingMix.lean). The earlier `lot_boundary` proves that some mix fits exactly when K + J ≥ 11. For t from 2 through 9 reserve A = ⌈(390,000,000 − 1,000,000 t)/720⌉ slots, the rest B. By `mixAt_iff` that plan fits exactly when K ≥ t and J ≥ 11−t. For **any** fixed mix, `reduce_mix` finds one of these eight that retains all its successes across the support. This reduction applies before seeing the counts.

- With copper known, choose t = min(K,9). With steel known, choose t = max(2,11−J). Either succeeds whenever any design mix can. For a smaller menu choose the largest t allowed by copper or the smallest allowed by steel. If no such t exists every menu choice fails.
- The reusable [ThresholdMenu.enough](../../proofs/ResearchLab/Information/ThresholdMenu.lean) and `menu_rule` prove the copper rule for any menu. `one_report` handles the unrestricted order. `copper_optimal` uses the general `oracle_bound` to prove minimum weighted miss loss against **every** two-count policy, for all nonnegative weights on counts at least two. No independence or prior is needed.
- To cover every feasible state, eight distinct actions are necessary. By `distinguish`, a single mix cannot cover two boundary pairs (k,11−k) for k from 2 to 9. A pairing that rules out some states may need fewer actions. The [tests](test_commitment.py) check both one-count rules on every menu and count pair.

## How many plans to qualify

With independence, try a 95% complete-order target. This threshold was chosen after seeing the scores to illustrate the rounding problem. Qualification costs and deadlines are outside this exercise.

| Maximum plans | One optimal set of t values | Success |
| ---: | --- | ---: |
| 1 | 5 | 82.9709% |
| 2 | 3, 7 | 92.4280% |
| 3 | 3, 5, 8 | 94.9587% |
| 4 | 2, 4, 6, 8 | 95.9633% |
| 8 | 2 through 9 | 97.2629% |

Three plans round to 95.0% at one decimal place and still miss the target. Let T(t) be the unnormalized weight of counts at least t. Add splits in ascending order. Each new plan adds states whose steel count now qualifies for the first time. Its weight is T(t) × (T(11−t) − previous steel tail), starting with previous tail zero. Divide the total by W² = 414,081,801. `three_bound` checks the score for all sorted triples including repetitions. `first_four` proves the sharp three-plan score of 393,206,814 and a four-plan witness over the target. Python checks this formula against the bills on all 255 nonempty menus and computes all ties. The formula assumes independent counts.

## A guarantee with no early information

Choosing t = 5 fixes 534,723 units of A. The only failures have K ≤ 4 or J ≤ 5. Their combined weight is at most 1,281 + 2,331 out of 20,349 for **any** pairing. Thus even a fixed plan guarantees 797/969. The earlier [transport bound](fast-posterior.md#what-a-linear-program-adds) supplies a feasible pairing where even a fully informed decision cannot do better. The [certificate checker](posterior_fast.py) verifies both margins and equality with the bound. This proves the maximin value for the fixed buyer as well. A mixture of plans cannot beat the informed buyer on that table.

The tied independent choices t = 5 and 6 each have this floor. Other representative splits require at least seven lots of some metal, giving an upper bound of 16,653/20,349 below that floor. An asymmetric pairing can break the tie. Information can still matter greatly away from the least favorable pairing. Assuming opposite counts instead of independence increases the benefit from 14.29 to 17.75 percentage points.

## A sender who can react

The buyer publishes a deterministic rule. The sender sees that rule and both counts, and can report K or K+1, whichever causes a miss. The buyer sees only this report r. No audit, sanction or other strategic response follows. This is an adversarial stress test. No evidence about a supplier's behavior enters it.

Trusting r and using min(r,9) guarantees just 11/17. When K < 9 the extra lot can trigger a plan that needs more copper than exists. Instead choose t = max(2,min(9,r−1)). This guarantees 395,711,658 / 414,081,801 under independence. The sender can tell the truth when that hurts more. For instance, with K = 5 and J = 6, the cautious rule needs a report of six to deliver, while the trusting rule needs five.

The two actions at reports k and k+1 must **both** work for the order to be safe at k. The [program](order_commitment.py) searches those adjacent choices by dynamic programming, testing the bills directly. At each step keep the best cumulative success weight ending at each action. Lean checks a separate upper bound. `step_bound` charges any possible gain on the boundary cell (k,11−k) to the previous row that becomes vulnerable. The credits cancel along the path. `guarded_optimal` proves no deterministic rule over the eight splits beats this score and the cautious rule attains it. The pointwise reduction of mixes preserves successes against both reports. The proof assumes these weights and this reporting game. Larger errors, hidden rules or another loss require a new calculation.

## Units left unbuilt

For a fixed plan a, let Q be the best unrestricted integer output up to a million given copper C and steel S in grams. `cancellable` proves that output q is possible exactly when an unrestricted mix can deliver q and two extra inequalities hold. Because units can be removed, the maximum with cancellation is

```text
min(Q, floor((C + 720 a)/6790), floor((S + 5250 (1,000,000 − a))/12480))
```

The search uses 8,605 choices of a from 530,285 through 538,889. Below this interval the steel cap cannot bind even at minimum steel, so moving up to the endpoint weakly improves output. Above it the copper cap cannot bind even at minimum copper. The eight-plan reduction for complete orders does not apply here.

With independent counts one optimal fixed plan reserves 532,952 A units. Learning both counts saves about 52.66 units on average. Steel gives almost all that benefit on its own. One more A slot can ease the copper cap by 720/6,790 of a unit but tighten the steel cap by 5,250/12,480. The bills are asymmetric even though the complete-order threshold is symmetric in the counts. The enumerated optimal policies and expectations are numerical checks. Lean verifies the cancellation condition.

## Replay and limits

- Run `just verify-commitment` and `just verify-proofs`. [CheckCommitment](../../proofs/CheckCommitment.lean) matches all 17 weights, eight tails, eight mixes, reported menu scores and the guarded score to the public output. Python recomputes the tables. Tests alter a timing label, a percentage and a quantity. These checks cover the tables and specified cases. An incorrect question shared by both implementations can still pass.
- Run `just knowledge brief research/trade-stop/commitment.md --without assumption:lot-independence`. Separate the review of the percentage results from the distribution-free rule. Withdrawing accurate early reports requires a different review. A missing link can hide a dependency.
- Local abstract searches across PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, all dates, limit five, returned one match for “value of information” “optimal transport” (arXiv 1908.09211), none for “value of information” “two-stage” “stochastic programming” or “probability bounds” “fixed marginals”, and one for “decision” “proof” “knowledge graph” “provenance” (arXiv 2610.06549). Neither match supplies observations on these decisions. The [original materials](materials.md) and [sampling assumptions](posterior.md) define this scenario.
- Before any real forecast, record the mix freeze date, copper and steel report timestamps, subsequent revisions, cancellations and actual output. Seal predictions for both completion and missing units before scoring unseen orders. A statement that the count was available after the freeze cannot establish the value of an earlier report.
