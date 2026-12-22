# Value of information

[Reserving the last slot](slots.md). Run `just verify-frontiers` with Git inputs.

**Which question is worth asking next, and when should we stop investigating?**

A patient record is incomplete. A shipment may be late. An invoice and its export disagree by a cent. In all three cases, we can spend time investigating, or make the best decision we can with what we know. The interesting case is when one answer changes which question we should ask next.

Compare exact planning, one-step lookahead and tabular Q-learning in three small, synthetic investigations. The examples run offline using only the Python 3.12–3.14 standard library. They contain no patient records. The utilities are invented for the exercise and have no clinical interpretation.

[Shipment proof](../../proofs/Studies/Supply.lean). `Studies.Supply.delay_budget` uses the synthetic net utilities 3.10 and 1.00 from `python3 research/value-of-information supply --trace`. With no later queue and an extra charge only on the two-check policy, a charge of 2.10 utility units gives a tie. Lean works in tenths. Run `just verify-proofs` to verify the threshold.

For a decision based on the missing judgments from a real search, try [which paper to review next](../question-search/review.md). The comparison counts come from the search. The probability models are illustrative.

For a shared resource, [who gets a second opinion?](../second-read/decisions.md) compares planning with known rates to a hindsight bound on real rereads. The cost of a review includes the opportunity another case loses.

For a decision where an opportunity expires, [two timed measurements](../micromachines/measurement.md#when-the-first-purchase-is-worth-zero-alone) use this solver. Waiting for the next frame closes the first window. Each reading alone is worthless for identifying the machine, but an adaptive pair can pay.

## Try an investigation

From this directory (`cd research/value-of-information` at the repository root), start with the rounding example. The trace shows why either question alone is a losing proposition and asking both can pay off.

```bash
python3 . rounding --trace
python3 . patient --given note=positive
python3 . supply --budget 1 --trace
python3 . --episodes 5000 --runs 10 --seed 0
```

Each row allows **up to** the indicated number of questions. `net` is the best expected final utility after paying for questions. `gain` subtracts what we could get by stopping immediately. With `--given`, earlier answers are known and their costs are sunk. `--trace` lists the value of each first move with its best continuation, then the possible paths and their probabilities under the optimal policy.

## What changes when we can ask twice?

| Case | Stop now | Up to one question | Up to two | Greedy with two |
| --- | ---: | ---: | ---: | ---: |
| [Patient evidence](cases/patient.json) | 0 | 0.30 | 0.53 | 0.53 |
| [Late shipment](../../data/supply-chain/supply.json) | 0 | 1.00 | 3.10 | 2.60 |
| [Invoice rounding](cases/rounding.json) | 0 | 0.00 | 3.00 | 0.00 |

These are expected net utilities within each example. The units differ across examples.

**Patient evidence.** Continuing has utility 0. Changing has utility +10 in 12 of 40 weighted possibilities and −10 in the rest. Switching immediately is worth −4. Each question costs 0.20. A positive note occurs 10% of the time and raises the chance of benefit from 30% to 75%. With only one question, the net gain is 0.10 × 5 − 0.20 = **0.30**.

When a second question is allowed, look up the report only after a positive note. In 3 of the 40 possibilities the policy changes course and earns +10. Its expected cost is 0.20 × 1.10. The net gain is **0.53**. The joint table is one explicit assumption about how the two sources overlap. Their individual accuracy alone cannot determine this answer. Try `--given note=negative` and see why the policy stops.

**[Supply chain](../../data/supply-chain/).** With one question, calling the supplier wins. With two, checking tracking first wins. Tracking is current 60% of the time and the policy stops. Otherwise a call distinguishes a pending shipment from one already in transit. The extra question allowance reduces expected spend from 1.00 to 0.90.

**Software correctness.** The invoice and the export each round either per line or after summing. Knowing just one convention leaves the probability of disagreement at 50%. Either inspection alone costs 0.50 and cannot improve the decision. The pair reveals whether aligning rounding is worthwhile. A one-step policy stops immediately and misses the gain of **3**.

## Where reinforcement learning fits

The unknown world is fixed within an episode. The observable state is the set of answers already obtained and the remaining question allowance. The **belief** is the prior restricted to worlds agreeing with those answers and renormalized. This makes the setup a small [partially observable decision process](https://people.csail.mit.edu/lpk/papers/aij98-pomdp.pdf).

Let $b$ be the belief, $D$ the observed answers and $h$ the remaining allowance. Each terminal action $a$ has utility $U(a,w)$ in world $w$. Stopping now is worth

$$S(b)=\max_a\sum_w b(w) U(a,w).$$

Let $Q(D)$ contain the questions still available. With questions left, compare stopping with paying for one question $q$ and choosing again after observing $y$.

$$V_h(b,D)=\max\left(S(b),\max_{q\in Q(D)}\left[-c_q+\sum_y P(y\mid b,q)V_{h-1}(b_{q,y},D\cup\{(q,y)\})\right]\right).$$

Here $b_{q,y}$ is the updated belief. With no questions left, $V_0=S$. The **net value of further investigation** is $V_h-S$. Break ties in favor of stopping, then by the order of choices in the case file. With one question this reduces to the expected value of sample information less acquisition cost. With several questions, a first answer can be valuable because it makes another investigation useful. [Hay et al.](https://proceedings.mlr.press/r10/hay12a.html) study the related decision of when further computation is worth its cost.

The same [model](voi.py) supports three policies.

- **Exact planning** knows the joint table, uses rational arithmetic and caches the best continuation for each reachable state. Use it as a reference on small cases. The state space can grow exponentially.
- **Greedy** uses the same model but looks only one question ahead at each step. It can still ask multiple questions.
- **Q-learning** sees a state, its available moves and the reward for its choice. A question pays its negative cost. A terminal choice pays its utility and ends the episode. Learning uses 30% random exploration, no discounting and a step size of $1/N^{0.8}$ after $N$ visits to a state-action pair. Evaluation turns exploration off. [Janisch et al.](https://cdn.aaai.org/ojs/4287/4287-13-7341-1-10-20190706.pdf) use the same idea of buying observations or ending with a decision in a larger classification setting.

All three policies are scored by replaying **every weighted world**. A learned policy can take a different path yet match the optimal return. `learned` is mean net utility across training seeds. `gap` is optimal minus that mean. `optimal runs` counts exact return matches before rounding.

## Experiment 1 · Learning the policy

Does a learned policy recover the benefit of asking complementary questions? Keep the model and hyperparameters fixed and change the training budget.

```bash
python3 . --episodes 200 --runs 10 --seed 0
python3 . --episodes 5000 --runs 10 --seed 0
```

For the two-question rows, Python 3.14.8 gave these results over seeds 0 through 9. Training starts over for each case, question limit and seed. These are small reproducibility checks with a fixed simulator.

| Case | Optimal runs at 200 episodes | Optimal runs at 5,000 | Mean net at 5,000 |
| --- | ---: | ---: | ---: |
| Patient evidence | 0/10 | 8/10 | 0.45 |
| Late shipment | 0/10 | 9/10 | 3.05 |
| Invoice rounding | 0/10 | 10/10 | 3.00 |

At 5,000 episodes the learned policy recovered the value of both rounding checks in all ten runs. Training and evaluation use the same synthetic distribution. The experiment measures how well a policy learns these cases. It tells us nothing yet about transfer to a different population, organization or software project.

## Experiment 2 · When does a second source help?

The patient example assumes the report catches every misleading positive note. Keep each source’s performance fixed and change **which errors overlap**. Run `python3 overlap.py` to reproduce the [sensitivity analysis](overlap.py).

| Share of false positives the report catches | Best net utility with up to two questions |
| ---: | ---: |
| 0% | 0.3000 |
| 8% | 0.3000 |
| 9% | 0.3025 |
| 50% | 0.4050 |
| 100% | 0.5300 |

The report costs 0.20 after a positive note, which occurs 10% of the time. The expected extra cost is **0.02**. False positives occur in 1 out of 40 cases. Catching a fraction $x$ of them avoids an expected loss of $10x/40$. The follow-up pays when $0.25x > 0.02$, or **above 8%**. The test checks both margins and the predicted gain at 101 settings. This threshold belongs only to these invented weights, costs and utilities.

For literature retrieval the analogous question is whether a second paper adds independent evidence or reuses the same cohort. The one-source scores cannot answer that.

## Experiment 3 · Can missing data change the next question?

Our [paper search](../../papers/) turned up [HPOQuest](https://arxiv.org/abs/2609.18431), a preprint on sequential questions for rare disease diagnosis. Its benchmark simulator answers negatively when neither a finding nor a more specific descendant appears in the recorded positive findings. This suggested a separate question about the value of retaining an explicit unknown answer. The example below uses invented numbers and makes no estimate of that system's performance.

Suppose a reviewer must decide whether a report supports a claim. The prior probability is 60%. A correct call earns 100 points. A record lookup costs 2 points and is 90% accurate when recorded. A second, independent review always gives an answer, is 70% accurate and costs 3. With one lookup available, which one should we buy?

Run `python3 missing.py` here. At 50% coverage the record is missing independently of the truth half the time. Out of 100 weighted cases, 27 real positives and 18 real negatives are correctly labeled. Among the 50 unknowns, following the prior gets another 30 right.

| Treatment of missing entries | Record, net | Review, net | Best first lookup |
| --- | ---: | ---: | --- |
| Preserve unknown | 27 + 18 + 30 − 2 = 73 | 67 | Record |
| Encode as a negative | 27 + 18 + 20 − 2 = 63 | 67 | Review |

For recorded fraction $c$, preserving unknown gives $60 + 30c - 2$. Folding blanks into negatives gives $\max(60, 40 + 50c) - 2$ since the reviewer can still ignore an unhelpful lookup. The two representations strictly prefer different questions for $0.30 < c < 0.58$. The [test](test_voi.py) checks both expressions against exact enumeration at all 101 integer percentages.

The next test on real retrieval tasks should distinguish a documented negative from a field that was never collected. Recording itself can depend on the condition. Hold out entire studies, vary the missingness process and compare decision value at an equal review budget.

## Extend the topic

Copy a case JSON file and pass its path instead of a built-in name. `costs` gives each question a nonnegative price. Each row in `worlds` needs a positive integer `weight`, a string answer to every question, and numeric `utility` for every terminal decision. Weights normalize automatically. Repeated sources, conflicting evidence and missing answers can share a row. Give unavailable evidence its own answer such as `unavailable`. Every question is single-use. A policy can see only observed answers and the remaining budget.

## Run the tests

The [checks](test_voi.py) cover the worked examples, dependence between sources, invalid actions and agreement with exhaustive decision rules on 50 generated one-question problems. Only the tests need pytest.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest
.venv/bin/python -m pytest -q
```

## Research questions

1. **What if overlap is unknown?** Compare a policy that assumes independence with one that trades a little average value for lower worst-case regret over several possible patterns of shared errors.
2. **What should transfer across groups?** Learn observation probabilities with hierarchical Bayesian partial pooling. Hold out whole sites or projects and compare regret and calibration against pooled and separate models. The current tables supply a known prior.
3. **Which acts are feasible?** Extend the current budget and single-use rules with prerequisites, incompatibilities and deadlines. A constraint solver could supply the legal moves at each state. Both planner and learner must see the same moves, including the ability to stop.
4. **When does learning pay?** Vary the number of sources and the cost of delay. Compare decision regret, training cost and time per new decision against exact search where possible. [Huang et al.](https://arxiv.org/abs/2411.02064) describe learning experiment selection with the downstream decision in mind.

A possible PubMed exercise is to withhold a reviewer's assessment of a statistical flag. Let a policy spend part of its reading budget to retrieve the methods paragraph or a published correction. Measure false alarms, missed issues and reading effort on held-out papers. A study using real data would need source-level labels, separation of repeated cohorts and independent review.
