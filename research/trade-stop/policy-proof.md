# When can a proof replace a simulation?

**A buyer can get 95% of the best guarantee and still miss more than one delivery in ten.** When both lines sometimes shut down together, the buyer can even get closer to optimal while customers receive less. A report on resilience should give both the service level and the value of changing policy.

These are exploratory tests. We tried to eliminate an entire class of decisions, solve an adversarial game for every finite deadline, then certify a decision without solving for the optimum. We allowed exact calculation and proof, with zero sampled paths for the guarantees. We used small enumerations to check the questions. Only the first test touches [a previous network calculation](order-agents.md). All rates and prices in the other tests are invented.

## When early orders disappear

In the worldwide Chinese export stop, buyers can react to short deliveries by asking for future installments early. Can we drop that behavior when calculating output? For one supplier rule we can drop **every** such policy, even if a buyer reacts to the full history.

1. A supplier fills its documented current orders proportionally before considering advances. It may divert at most the total of its original standing orders for one period. Route quantities are fixed nonnegative rationals in common units.
2. At the beginning there is no credit for earlier advances. So current claims already exhaust the smaller of the supplier's available quantity and that standing total. Nothing remains for advances. Each buyer receives at most one installment, so next period's advance credit is zero again. Physical stock is separate.
3. Use the same initial production state and shocks in both runs. Future capacity and production may respond to actual deliveries, inventories and the date. They cannot respond directly to bids or private signals. Induction now gives equal deliveries on **every route at every date**, and equal production. The order histories themselves can differ.

[The network proof](../../proofs/ResearchLab/Economics/AdvanceOrders.lean) gives `ResearchLab.AdvanceOrders.policy_invariant` and `withdrawals`. [The application](../../proofs/Studies/AdvanceOrders.lean) gives `Studies.AdvanceOrders.reference_paths` for 15-day periods, 30 days to qualify, 80% eligible replacement and diversion up to 10% of final sales scaled by the previous output rate. The theorem takes that production rule as an input. We still have to calculate the physical path once.

[The saved runs](order-agents.json) agree in all **23 windows across 12 settings**. Requested volume changed in all 23. The reported US vehicle, household electronics and investment electronics days and the change in total fills matched between fixed orders and protected orders under the cap. These are rounded summaries from the same simulation, with overlapping scenarios. This checks the correspondence to the [implementation](order_agents.py), without verifying its floating-point code or the actual conduct of suppliers.

**Two ways to break it.** Give two buyers one unit due each. Under the cap, pool one buyer's extra order with current claims. A scarce unit splits ⅔ and ⅓ instead of half each (`without_priority`). Restore priority but lift the cap to 2½. The same extra order now wins half a unit early and changes tomorrow's credit (`without_limit`). With positive advances, `clear_eq_iff` gives the exact local boundary. An available amount above current claims changes deliveries. The first field check is whether suppliers verify due dates, whether shipment ceilings really bind and whether bids themselves affect future capacity.

## A deadline game

A buyer needs one qualified lot by the deadline. At each attempt the buyer selects A or B. A competing allocator leaves just one available. A mismatch always fails. A match succeeds with conditional probability at least ¾ on A and ½ on B. Both can see the previous failed pairs and adapt. Their current draws are private and independent given that history. We allow rational mixing at each history. The objective is the worst-case chance of receiving the lot. All failures cost one attempt. There is no further price, delay preference or reward for extra lots.

If the buyer chooses A with probability *p*, the two worst immediate payoffs are **¾p** and **½(1−p)**. They coincide at *p* = ⅖, giving 30%. At the lowest admissible rates an allocator leaving A with probability ⅖ holds **every** buyer to 30% in that round. These witnesses in opposite directions are what establish optimality. A known deterministic buyer can be shut out completely. An allocator who can see today's draw can shut out a randomized buyer too.

The same argument applies after each failure. With conditional success at least *r*, the remaining failure probability falls by a factor of at most 1−*r* each round. The opposing witness gives the matching upper bound. No independence across dates is required. Thus for *n* attempts the exact optimum is **1−0.70ⁿ**. A fair coin guarantees **1−0.75ⁿ**, attained against B alone at the weakest rates.

| Attempts | Best guarantee | Fair coin | Fraction of best |
| ---: | ---: | ---: | ---: |
| 7 | 91.765% | 86.652% | 94.428% |
| 8 | 94.235% | 89.989% | 95.494% |
| 9 | 95.965% | 92.492% | 96.381% |

The ratio first passes 95% at **eight** and stays above it at every longer finite horizon. At eight, even the optimum misses a 95% service target. The ratio is a comparison of worst-case values. It carries no statistical confidence level. If the only goal is the best guarantee, use ⅖. The coin is a deliberately simple test policy.

[The recursion](../../proofs/ResearchLab/Information/Retry.lean) reuses the conditional mixtures from [the tariff game](../capital-worlds/tariff-tree.md#checking-deviations). `ResearchLab.Retry.floor`, `ceiling` and `relative` lift one-step inequalities to arbitrary deadlines. `predictable` covers pure strategies. [The application](../../proofs/Studies/Retry.lean) proves `Studies.Retry.value`, `fair_worst`, `ninety_five`, `early` and `under_ninety`. The program checks the formulas against a separate two-column optimization and 1,024 adaptive two-round rules.

### An outage can improve the ratio

Give both lines a common 10% chance of being closed, with identical marginal exposure at each scheduled date. The duration matters.

| Closure law | Attempts | Best guarantee | Fair coin | Fraction of best |
| --- | ---: | ---: | ---: | ---: |
| Fresh risk every round | 8 | 91.935% | 86.986% | 94.616% |
| Fresh risk every round | 9 | 94.113% | 89.914% | 95.539% |
| One draw for the whole episode | 8 | 84.812% | 80.990% | 95.494% |

For a fresh independent risk, multiply both per-attempt rates by 0.9 (`scaled_value`, `scaled_fair`, `delay`). For a single independent draw, a closed episode pays zero under every policy. Multiply **both final values** by 0.9. The persistent ratio stays the same for **any positive chance of an open episode**. Absolute service can approach zero while this relative test continues to pass. This second calculation is checked in exact Python arithmetic. It lies outside the fresh-risk theorem. A missed delivery changes what we know about a persistent closure. Measure runs of failures at the same suppliers before using either model.

## A price tree with a hidden mistake

Consider an illustrative put on one share. At dates 0, 1 and 2 the holder can take the positive part of 100 minus the current price. The starting price is 90. Each step multiplies price by 4/3 with probability ⅔ or by ⅔ otherwise. Discount one period by 0.9. The discounted conditional mean price equals today's price. These are pricing probabilities. We assume no dividends, fees or extra signals.

At 120, holding pays 6 in discounted expectation versus zero now. At 60, holding pays 30 versus 40 now. Start by waiting, then exercise only on the down branch. The result is **15.60**, compared with 10 immediately or **12.60** at expiry only. A program that inspects the last move before making the date-one choice scores **17.00**. Its apparent improvement over the best legal plan comes entirely from future information.

[The proof of optimal exercise](../../proofs/ResearchLab/Decision/Exercise.lean) allows private lotteries over plans at each history, with real probabilities. Waiting reveals the next move. Randomization conveys no extra information. At each date take the larger of immediate cash and the discounted expectation of next date's optimal value. `ResearchLab.Decision.Exercise.upper` bounds all such plans and `attain` constructs one achieving the value for any finite horizon. This is an exact recursion that can still be expensive to evaluate. [The two-step example](../../proofs/Studies/Exercise.lean) checks `Studies.Exercise.risk_neutral`, `first_move`, `optimal_policy`, `american_put`, `expiry_gap` and `preview_gap`. We separately enumerate the five distinct pure plans.

## A bound without pricing the tree

Change the starting price to 60 and keep the strike at 100. Allow any finite number of future exercise dates. Can we certify that immediate exercise is close to optimal without pricing every continuation?

Use a binary price model with positive prices and constant positive one-period discount *D*. At each price *s*, under the specified conditional probabilities, assume both

- **D E[S′ | s] = s** for next period's price S′, and
- **D E[1/S′ | s] ≤ 1/s** for its reciprocal.

The second condition is restrictive. For positive multipliers *u* and *d*, substituting the first equality makes the second equivalent to **D(u+d) ≤ 1+ud**. With no discount and *d* < 1 < *u*, it fails. The first tree's multipliers and discount pass. We tested this algebra separately on 27 combinations.

Try the function **B(s) = 2500/s**. The exercise payoff fits under it because 2500 − s(100−s) = (s−50)². The second condition says the discounted expected value of the next bound also fits under today's bound. Any mixture of exercise and waiting stays below it. [Induction](../../proofs/ResearchLab/Decision/ExerciseBound.lean) now covers every permitted plan, even when the horizon is huge.

At 60, immediate exercise gives 40. The upper bound is 125/3. So **40 ≤ optimum ≤ 41⅔** and 40 earns at least **96% of optimum**. Only the payoff and reciprocal inequality are needed to establish the cap. The mean condition keeps the comparisons inside this pricing convention.

**No larger uniform fraction works.** Take one step with discount 5/6. The price falls to 50 or rises to 50 + 22/*p* with probability *p* of rising. Both conditions hold. For 0 < *p* ≤ 0.44, waiting pays (125/3)(1−*p*). At *p* = 1% that is 41.25, so exercise need not be optimal. As *p* decreases toward zero the waiting value approaches the cap. The class allows arbitrarily large upside jumps.

**Remove the reciprocal condition.** An equal chance of 130 or 10/3, discounted by 0.9, still prices the starting share at 60. Waiting now pays 43.50. Taking 40 earns only **91.95%** of the one-step optimum.

The reusable theorem is `ResearchLab.Decision.Exercise.envelope`. [The application](../../proofs/Studies/PutRatio.lean) proves `Studies.PutRatio.cap`, `guarantee`, `member`, `wait_value`, `sharp` and `fails_without_drift`. The inputs describe hypothetical contracts in cash units. No asset returns, actual prices or continuous-time exercise are inferred here.

### Combining the two option proofs

Go back to the first price tree, this time at 60 with any positive number of moves left. The next prices are 80 and 40. Even the best plan after waiting is worth at most

**0.9 × [(⅔ × 2500/80) + (⅓ × 2500/40)] = 37.50.**

Taking 40 now wins at **every finite horizon** in that tree. The first proof identifies the optimal continuation as the payoff of an admissible plan. The second bounds it at just two successor prices. The broad model class gave a 96% guarantee. Its specific transition law settles the exact decision.

Here is the complete Lean check joining the two applications. It runs separately from the library audit. From the repository root after `just verify-proofs`, run

```sh
(
  set -eu
  cd proofs
  awk '/^```lean$/ {p=1; next} /^```$/ {p=0} p {print; n++} END {if (!n) exit 1}' \
    ../research/trade-stop/policy-proof.md > .lake/PolicyExample.lean
  lake env lean .lake/PolicyExample.lean
)
```

```lean
import Studies.PutRatio
import Studies.Exercise

open ResearchLab.Decision.Exercise Studies.Exercise Studies.PutRatio

example (n : ℕ) :
    step put 60 (value put n 80) (value put n 40) ≤ 75/2 ∧
    value put (n+1) 60 = 40 := by
  have h : Allowed put := by
    refine ⟨fun _ => rfl, ?_, fun s _ => (risk_neutral s).2.2.2, ?_⟩
    · intro s hs
      simp only [put]
      constructor <;> positivity
    · intro s hs
      simp only [step, put]
      field_simp
      linarith
  have bound (s : ℝ) (hs : 0 < s) : value put n s ≤ 2500 / s := by
    rw [← attain]
    exact cap put h _ _ s hs
  have wait : step put 60 (value put n 80) (value put n 40) ≤ 75/2 := by
    change 9/10 * (2/3 * value put n 80 + (1-2/3) * value put n 40) ≤ 75/2
    linarith [bound 80 (by norm_num), bound 40 (by norm_num)]
  refine ⟨wait, ?_⟩
  rw [value, show put.up 60 = 80 by norm_num [put], show put.down 60 = 40 by norm_num [put],
      show put.payoff 60 = 40 by norm_num [put]]
  exact max_eq_left (by linarith)
```

## What to carry into the world model

For a nonnegative objective, find a feasible policy guaranteeing *L* and a bound *U* no allowed policy can exceed. If **L ≥ 0.95 U**, a proof of those two inequalities settles the relative question. Multiplicative comparisons can be meaningless for zero or negative values. Report the absolute gap too. For the put it is at most 1⅔ cash units.

A solver or simulation can propose the policy and look for a state that violates the bound. Lean checks a proposed argument for every state within its scope. There is no general promise of a short argument. Search can remain expensive, and the conditional law and information available to each party still need evidence.

For the next supply test, record qualified receipts and missed orders by customer, the last date an order can be changed and the duration of shared outages. Compare a buyer who can commit before anyone sees the allocation with one who observes it. Require an absolute civilian service floor before ranking policies by relative value. The game here says nothing about which country wins an embargo.

## Method and search

The methods have precedents. [MIT's stochastic games supplement, S6.3](https://www.mit.edu/~6.7980/stochastic_games.html) describes the zero-sum update. [Chicago Lecture 15, p. 1](https://www.stat.uchicago.edu/~lalley/Courses/391/Lecture15.pdf#page=1) states the stopping-time restriction. [Schäfeller and Abdulaziz, abstract](https://arxiv.org/abs/2206.02169) describe formally verified methods for infinite-horizon Markov decisions. We use finite problems here. These readings explain the methods. They provide no numerical rates for the examples.

On 2026-12-29 we ran `lab-papers --json search QUERY --scope abstract --limit 5` against PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, newest first, without date or availability filters. The two lecture notes supplemented the local search. A zero count concerns an exact query in this library.

| Query | Hits | Returned identifiers |
| --- | ---: | --- |
| `"optimal stopping" "upper bound" "American options"` | 0 | None |
| `"verified" "dynamic programming" "Markov decision"` | 2 | PMID 37328495, arXiv 2206.02169 |
| `"approximately optimal" "stochastic games"` | 3 | arXiv 2611.01151, 2412.16934, 2409.05683 |
| `"binomial model" "option pricing"` | 7 | arXiv 2310.12500, 2303.02317, 1712.03566, 1707.01600, 1612.01979 |
| `"rationing game" "allocation"` | 0 | None |

## Replay

Start with `just verify-policy-proof` from the repository root. The [driver](policy_proof.py) and [tests](test_policy_proof.py) use the saved order summaries and exact rational arithmetic. [Results](policy-proof.json) store fractions as numerator and denominator pairs. `just verify-order-agents` also compares 648 two-buyer splits against the network code. Run `just verify-proofs` for the Lean library and axiom audit. The illustrative numbers are explicit terms in the four applications. Lean does not read the simulated summaries.

The [release](../../releases/policy-proof-v1.json) fixes code and three [method sources](policy-readings.json). The two data replays below need the corresponding private archives. The last command requires the [pinned Lean package cache](../../proofs/README.md#run-the-checks).

```sh
just replay policy-proof-v1 policy-proof
just replay policy-proof-v1 policy-proof-data
just replay order-agents-v1 order-agents-data
just replay policy-proof-v1 cached-proofs proofs/.lake/packages
```

[Dependencies and failure tests](../../frontier/lineage/policy-proof.json) separate the assumptions for each claim. Try `just knowledge impact assumption:put-reciprocal --kind claim`.
