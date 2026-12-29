# Can an earlier tariff date pay for the information it brings?

**Two processes give exactly the same evidence on the first decision. They reward opposite plans over time.** In one, a single unobserved response rule governs every encounter. In the other, the rule is drawn afresh each time. In our example an early move costs 0.00057039 more than waiting on average. With a fixed rule it becomes worth making that move at 84 decisions remaining. With fresh draws it never does.

This is a thought experiment built from the [2019 bargaining exercise](tariff-game.md#what-the-identical-fit-conceals). That model lost to a simpler statistical control. Its two response rules were constructed to agree at observed pressure. We have no measured probability of persistence or estimate of the US benefit. Neither the horizon nor the probability thresholds below are historical estimates.

[Results](learning-results.json) · [Exact recursion](tariff_learning.py) · [Independent trees](test_tariff_learning.py) · [Lean application](../../proofs/Studies/TariffLearning.lean) · [Dependencies](../../frontier/lineage/tariff-learning.json)

## What the planner sees

Imagine a sequence of comparable, fresh decisions. Washington chooses zero additional pressure, delay or immediate pressure. It then sees just one bit about the Chinese response. Was the product listed? It cannot observe the response rule, its realized payoff, a private buyer report or what would have happened under a different date. The model knows mean consequences, including concessions, for each rule. All payoffs below are in the same abstract units.

We use the two averages across 137 delayed groups and two family priorities in [the published continuation table](bargaining-results.json), at `policy.responses`. Each future decision has those same probabilities and costs. A fixed rule means the probabilities stay fixed, with fresh independent draws. A calendar with 137 linked products does **not** provide 137 independent experiments. Our horizon of 137 illustrates that distinction.

| US move | Listing chance if responsive | Listing chance if frozen | Gain over waiting if responsive | Gain over waiting if frozen |
|---|---:|---:|---:|---:|
| Zero | 55.81% | 57.80% | −0.00050776 | −0.00592108 |
| Delay | 58.10% | 58.10% | 0 | 0 |
| Immediate | 65.01% | 58.98% | −0.00123988 | +0.01214994 |

The responsive version rewards concessions differently when US pressure changes. The frozen version keeps that part of the reward fixed. Following the [one-date example](tariff-game-menus.md#one-date-or-many), use benefit 0.006 times pressure, minus each continuation cost. All three actions must be available. Earlier US targeting, effects across products and the ability to hide responses can invalidate this comparison.

On the last decision, waiting beats immediate pressure if the chance of the responsive rule exceeds 90.74%. We chose **95%** to put learning in conflict with the immediate incentive. That choice came after seeing the costs. With an even prior the planner would already move immediately.

## When learning changes the first decision

Add the gains over all remaining decisions without discounting. After an immediate move, a listing raises the odds of the responsive rule by a factor of 0.6500921216 / 0.5897933258. An omission multiplies them by 0.3499078784 / 0.4102066742. Waiting leaves the odds unchanged. Early exploratory moves can therefore make the remaining sequence more valuable, especially when the less likely frozen rule holds.

| Decisions remaining | First move | Expected gain of the best plan over waiting throughout | Gain of that same plan if the rule actually resets |
|---:|---|---:|---:|
| 1 | Wait | 0 | 0 |
| 83 | Wait | 0 | 0 |
| 84 | Immediate | 0.00000526 | −0.00339617 |
| 137 | Immediate | 0.00272506 | −0.01023050 |
| 1,000 | Immediate | 0.27634404 | −0.10740214 |

Forcing the first experiment with 83 decisions left costs 0.00002309 even after optimizing all later choices. The value at 84 is tiny. A strict change in the preferred action need not make the opportunity economically important.

With 137 decisions left, the planner expects to test 17.22 times if the rule is responsive and 37.87 if frozen. The gain is only **3.27%** of what knowing the rule from the start would deliver. Replacing half of the reports by random draws from each move's midpoint removes even this gain. At the midpoint itself, a change of at most 3.015 percentage points in each listing rate erases all information while preserving the payoff vectors. This is a sensitivity calculation.

## How sure must we be that the rule persists?

Let w be the probability of a fixed rule. Conditional on persistence the rule is responsive with probability 0.95. Otherwise each period independently draws a responsive rule with probability 0.95. Either process has the same listing probability and expected payoff for **every** candidate opening move. Only dependence across repeated actions can separate them here.

At 137 remaining decisions we get two cutoffs.

* **78.97%** is the break-even probability for the plan designed under certain persistence. Evaluate that unchanged plan in both processes and average the two gains.
* **70.38%** is the lowest break-even probability across plans designed with persistence uncertainty in mind. A strictly positive gain requires w above that cutoff. At exactly the cutoff, waiting forever is also optimal.

At w = 75%, using the first plan loses 0.000514. Accounting for uncertainty when planning earns 0.000258. The [tests](test_tariff_learning.py) check those signs and bound the second cutoff between 0.70382547 and 0.70382548. A first move and report have the same distribution for every w. Repeated observations on a genuinely comparable menu could help distinguish the processes.

For a plan with gain g under fixed rules and h under fresh draws, its weighted gain is w g + (1 − w) h. Every nontrivial plan loses under fresh draws. Start by solving at w = 1. Take that plan's exact break-even weight −h/(g−h) and solve again there. If a plan still gains, it must cross at a lower weight. Four successively lower crossings and a final zero optimum certify the last one. The [results](learning-results.json) record each triple in order as weight, g, h. All comparisons precede decimal rounding.

## Why the tree can be smaller

**Zero pressure can teach the planner something.** Removing it merely because it loses today would be a mistake. Instead we reproduce its information and improve the current reward in each state. With probability 33.0191% choose immediate pressure and reverse the observed bit. Otherwise wait, ignore the report and manufacture a listing bit with probability 66.0760%. Both coins are private to the calculation. Use the simulated bit to choose the original continuation. This reproduces the zero-pressure report under every rule, including fresh draws. At least one deterministic plan in the mixture does as well in expectation for the given prior.

Once zero is eliminated, waiting returns an uninformative bit. If a planner would wait today and experiment later, it could start that experiment now and append a wait instead. Thus an optimal plan either stops permanently or tests immediately and reconsiders. This requires an unchanged environment, equal weighting of future payoffs and no informative outside news during a wait.

For unnormalized state weights m, immediate gains g and listing probabilities y, the recurrence is

    V(0, m) = 0
    V(n+1, m) = max(0, sum(m*g) + V(n, m*y) + V(n, m*(1-y)))

Products inside the state vectors are componentwise. The sums in the two branches already include the probabilities of reaching them. At a fixed depth only the listing count matters. The [solver](tariff_learning.py) uses scaled integers for all choices and verifies the payoff by propagating live histories forward under each rule. The 1,000-round case requires 500,500 decision states. A separate enumerator explores all three moves and both reports at every history in 72 four-round cases, with 18,648 nonterminal nodes in total.

## What Lean proves

The [reusable result](../../proofs/ResearchLab/Information/Experiment.lean) allows any finite hidden state set. `ResearchLab.Experiment.upper` bounds every deterministic full-history plan under the stated simulation and observation assumptions. `attain` constructs an attainable value, and `silent` establishes the uninformative case. The [application](../../proofs/Studies/TariffLearning.lean) verifies the exact mixture in `Studies.TariffLearning.imitation` and combines the bounds in `compressed`. `redraw_loss` rules out improvement under independent redraws. `cutoff` proves how a tie and an upper bound certify the persistence threshold. `pooled_imitation` and `no_gain` handle the equalized reports.

A [Lean input check](../../proofs/CheckTariffLearning.lean) compares the six public listing probabilities and six costs to the application as exact decimals. Python supplies the large dynamic program and the numerical cutoff. Lean checks the reduction and the cutoff argument. No proof here identifies the true beliefs, validates the original fit or verifies the Python implementation.

## What could break the result

The key measurement would be a panel with repeated comparable choices, known feasible timing changes and dated reactions. Test whether a residual response after an early action helps predict the next response after controlling for product, demand, eligibility and announcement timing. Compare against a fresh-rule process off the training sample. A common commodity shock, changes in the policy menu and strategic adaptation can all create or destroy dependence. A planner that observes more than a binary listing, or faces a government that anticipates the experiment, needs a new continuation model.

For methodological context see [Niño-Mora, pp. 2–3](https://arxiv.org/pdf/2207.14189#page=2) on finite-horizon stopping with a known alternative and [Kosenko, p. 2](https://arxiv.org/pdf/2110.11399#page=2) on simulating one experiment from another. The reductions above are verified directly. Local search used `lab-papers --json search QUERY --scope abstract --source both --limit 5`, all dates, newest first. PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6` returned zero for each query. arXiv `reading-04566c8439fd6f69` returned two for `"one-armed bandit" "finite horizon"` (2207.14189 and 2106.01165), two for `"Blackwell" "garbling" "experiment"` (2611.00510 and 2110.11399) and zero for `"experimentation" "tariff" "learning"`. These searches do not establish novelty.

## Replay

The [frozen release](../../releases/tariff-learning-v1.json) includes the six costs, six reporting probabilities and the executable question. Run `just replay tariff-learning-v1 tariff-learning` for the short checks, `just replay tariff-learning-v1 tariff-learning-deep` for all 1,000 rounds and `just replay tariff-learning-v1 knowledge` for the graph.

Run `just verify-tariff-learning` for the ordinary results, cutoff and tests. Run `just verify-tariff-learning-deep` to include all 1,000 rounds and `just verify-proofs` for the formal checks. No private files are needed. The [input study](tariff-game.md#replay) has a separate full replay from 35 archived sources.
