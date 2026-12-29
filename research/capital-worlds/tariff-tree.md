# Why a vulnerable industry might attract fewer tariffs

**A domestic buyer can protect the most vulnerable industry so often that a trading partner chooses to pressure it less.** In this constructed game, stronger evidence of vulnerability moves the target probability from 50% to 29% and the probability of a backup from 50% to 65%. No government behavior is estimated here. The example explains a difficulty in [inferring motives from actual tariff lists](tariff-test.md). A good target and a frequently chosen target can be different things.

## A single round

There are two product families A and B. One side chooses which family to put under tariff pressure. The buyer can reserve a backup for just one family. The choices are simultaneous. An uncovered family gives the sender a benefit and the buyer a loss, in separate arbitrary payoff units. Both outcomes are zero if covered in the final round.

Suppose there is an 80% chance that A is the more vulnerable family. A successful action against the more vulnerable family yields 2 for the sender and costs the buyer 3. For the other family the numbers are 1 and 1. Expected payoffs under the shared belief are below. Entries give sender gain and buyer loss as positive magnitudes.

| Sender targets | Buyer covers A | Buyer covers B |
|---|---:|---:|
| A | 0, 0 | 1.8, 2.6 |
| B | 1.2, 1.4 | 0, 0 |

The sender targets A with probability **35%**. That makes the buyer lose 0.65 × 1.4 = 0.91 by covering A and 0.35 × 2.6 = 0.91 by covering B. The buyer covers A with probability **60%**, leaving the sender indifferent at a gain of 0.72. Each side's mixture is determined by the other side's incentives. If the buyer could first observe the current target, it could always cover that family and lose zero. Branching on the target before optimizing the buyer's choice would silently give it that information.

In an interior mixture let a and b be the extra losses from leaving A and B uncovered compared to continuing. [Studies.TariffDelay.indifferent and inversion](../../proofs/Studies/TariffDelay.lean) verify the sender's probability b/(a+b) and its strict decrease in positive a holding b fixed. This comparison requires a genuinely scarce backup. The formulas can fail at a boundary or when firms can cover both families.

## A thousand rounds

The underlying vulnerability is fixed and unknown to both sides. Initially the two types are equally likely. After a covered action a **public** report points to the more vulnerable family with probability r/(1+r), independently across rounds conditional on the type. The base case takes r = 2. After k more reports for A than for B, Bayes gives odds r^k for A. Two positive reports give odds 4 to 1. An uncovered action ends the game. A match continues with both payoffs discounted by one half. At the deadline a match is worth zero.

No player has private information about the type. Their concealed current actions are independently randomized. Conditional on the public record, matching therefore adds no evidence about the hidden type. Both players observe the past moves. A report chosen by an informed lobby, a changing supplier or a private observation of inventory could invalidate this state description. The [separate bargaining protocol](tariff-game-protocol.md) addresses strategic reports.

At each public state replace the zero diagonals with the discounted expected continuation payoffs. Subtract those diagonal values from the player’s own off-diagonal payoffs when computing the mixture. For the buyer, use losses consistently. The [solver](tariff_tree.py) checks the interior conditions and fails if either proposed probability falls outside them. It uses integer arithmetic, then bounds the cost of rounding the proposed policies.

| Rounds at start | Report accuracy | Target A after two A reports | Cover A then | Initial sender gain | Initial buyer loss |
|---:|---:|---:|---:|---:|---:|
| 3 | 2/3 | 35.00% | 60.00% | 0.9803 | 1.3003 |
| 127 | 1/2 | 50.00% | 50.00% | 1.0000 | 1.3333 |
| 127 | 2/3 | 29.01% | 64.51% | 0.9943 | 1.3168 |
| 127 | 3/4 | 23.08% | 68.97% | 0.9881 | 1.2993 |
| 1,000 | 2/3 | 29.01% | 64.51% | 0.9943 | 1.3168 |

The first choices at the symmetric prior are always 50–50. The conditional choices require two matches and two A reports. Changing report precision changes the posterior after those reports. At fixed precision, comparing three and 1,000 rounds holds that posterior fixed and changes the value of future play. At discount one half, remote rounds matter very little at the start. Depth measures computational scalability here.

After t matches there are 4^t ordered histories of the matched family and the report. Only t+1 public states are needed for future payoffs. The [previous sequential model](overnight.md#what-makes-the-long-game-tractable) compresses ordered subtrees. This extension handles simultaneous mixed choices and checks possible deviations by players who can still use their complete histories.

## Checking deviations

For each player the solver maximizes utility, so the buyer's utility is negative loss. At a node it computes two bounds.

1. Round down the expected payoff of following the proposed mixed policy, using the children's lower bounds.
2. Against the same opposing policy, round up the best of the two pure moves using the children's upper bounds. This permits an alternative continuation after every joint action and every report. The pure moves are compared after averaging over the opponent's hidden current move.

The [Lean module](../../proofs/ResearchLab/Information/JointMove.lean) defines these local conditions in `Certificate`. `ResearchLab.JointMove.follow` and `deviate` propagate them by induction. `gain` bounds the improvement from **any** history-dependent deviation by the upper minus lower value at each live node. Apply it once per player. It assumes a fixed opponent rule, correct transition probabilities, nonnegative discount, valid reachable successor states and zero terminal value. An ending branch uses discount zero. Shared private randomization and a deviator who can see a simultaneous action are outside the proof.

[Recorded results](tree-results.json) cover 500,500 public states in the long game. The maximum upper minus lower value is 4 units at a scale of 10¹², so the computed bound is **4 × 10⁻¹² payoff units**. Coarsening to hundredths over 127 rounds gives 0.03. Lean proves the implication from valid local bounds. The Python arithmetic, the mapping from reports to states and the numerical tables are independently tested assumptions at the interface. The full Python run is not formalized in Lean.

## When can delay be optimal?

A separate result connects continuation payoffs to [the US timing question](tariff-game-protocol.md). Suppose a policymaker has three available pressures, 0, ½ and 1. Benefit is pressure times a common real number b. Expected costs a, d and f already include all responses to each alternative. The [timing application](../../proofs/Studies/TariffDelay.lean) proves these statements in comparable payoff units.

- `interval` and `possible` give the exact delay interval 2(d−a) ≤ b ≤ 2(f−d). It is nonempty exactly when 2d ≤ a+f.
- `reject` shows that if 2d > a+f+4e, for every b one of the two endpoints still strictly beats delay when each cost may be wrong by at most e.
- `robust` proves that a common b can support waiting throughout the independent error box exactly when 2d+4e ≤ a+f, for e ≥ 0.

Observed timing alone cannot estimate b. Removing the no-action alternative leaves only an upper bound on b, so any delay can be rationalized by a sufficiently low benefit. A shared shock may also make the full independent error box too pessimistic. The costs for this application have to come from the relevant alternatives. The two-family example supplies no national cost estimates.

## What to measure

Collect dated backup commitments and actual deliverable capacity **before** a list is announced. Compare otherwise similar product families at the same level of exposed production. If a backup is cheap or the target is disclosed early, rerun with those information sets. Observing substitution after a tariff may tell us little about which commitments the sender could anticipate.

## Replay

Run `just verify-tariff-tree` to regenerate all six [tables](tree-results.json) and execute the [tests](test_tariff_tree.py). They independently expand four small games, enumerating 1,812 nonterminal histories at depths three through six, and compare both exact follow and best deviation values against the compressed bounds. They also check the last-round information leak, the uninformative closed form and the delay conditions. Run `just verify-proofs` for the [axiom audit](../../proofs/CheckTariffDelay.lean).

The [pinned version](../../releases/tariff-tree-v1.json) needs no private inputs. Run `just replay tariff-tree-v1 tariff-tree` and `just replay tariff-tree-v1 knowledge` to repeat the numerical and graph checks.

No external numerical parameters are used. The choices are illustrative. Local abstract searches covered all years, newest first, four results per query in PubMed full-pubmed26n1767-e21942ab6af869c6 and arXiv reading-04566c8439fd6f69. “Stochastic games” with “one-shot deviation” returned none. “Dynamic games” with “public belief” returned arXiv 2009.04253, 1609.04221 and 1508.06269. “Partially observable”, “exploitability” and “games” returned 2610.36847 and 2008.12234. The [first abstract](https://arxiv.org/abs/2009.04253) considers private beliefs, a more demanding information structure than this public signal. Its conclusions are not premises of these calculations.
