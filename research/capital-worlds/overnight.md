# What can a free engineer deliver by morning?

**A good design can double as an experiment.** In the example below, the first product has a chance of working and teaches the engineer how to correct the next one. Spending the same scarce machine time on a separate calibration sample delivers fewer working units. If every batch is different, the value of that lesson disappears. If one design works in both conditions, the measurement becomes unnecessary.

We compare published machines, reanalyze physical trials and test how a lab and a buyer would behave under two contracts. We ask how much accepted output can change with unlimited design work. No empirical estimate of the speed of a future AI enters the game.

## What changed in the workshop

Read the papers in publication order. Record what was automated, who supplied the missing facts and what the machine actually did.

| At the time | What the authors could do | What still mattered |
|---|---|---|
| [Sutherland, Sketchpad, 1963, reprinted 2003, pp. 24–25](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-574.pdf#page=24) | Encode relations such as equal lengths once, satisfy them by computer and reuse a drawing as a component. | Someone had to specify the relations. A consistent drawing could still describe an unsuitable part. |
| [Lipson and Pollack, 2000, Table I and pp. 7–8](https://web.mit.edu/people/hlipson/papers/design.pdf#page=7) | Evolve body and controller together and print the structure. Motors were fitted afterward. | The best of three in simulation traveled 85.1 cm virtually and 23.4 cm physically after correction for scale. The virtual last place traveled 38.5 and 38.4 cm. Picking the simulator winner lost 15.0 cm against the physical winner over twelve cycles. The authors attributed much of the gap to slip and proposed using real feedback. |
| [Nehme and colleagues, November 2026 preprint, pp. 4–8](https://arxiv.org/pdf/2611.23855v1#page=4) | An agent requested physical measurements, revised its simulator, watched failed runs and redesigned the hardware and program. | With public part data, 15 simulated passes failed across 44 physical tries. A friction pin held about 4.5 N·mm against 24.5 assumed. People built the robots and ran the courses. |
| [AGCCD, December 2026, p. 1](https://arxiv.org/pdf/2612.23116) | Generate gripper geometry and controllers and diagnose failures. | Its reported initial trials were simulated. |

In both studies, contact with the surface could defeat a design that worked in simulation. The advance is that an agent can ask for a measurement and use it to correct its own model. On the initial designs, the revised RoboBuilder simulator had already seen the data. The paper separately reports 9 correct outcomes among 10 validation runs. Neither data point licenses a general probability of transfer.

### A check against the physical records

We joined the frozen [simulation table](https://huggingface.co/datasets/DeCoDELab/RoboBuilder/resolve/55b80cf4a125ba760c37f1a4894f7ce37fb64ce1/data/simulations.parquet), [designs](https://huggingface.co/datasets/DeCoDELab/RoboBuilder/resolve/55b80cf4a125ba760c37f1a4894f7ce37fb64ce1/data/final_designs.parquet) and [attempt metadata](https://huggingface.co/datasets/DeCoDELab/RoboBuilder/resolve/55b80cf4a125ba760c37f1a4894f7ce37fb64ce1/data/real_videos.parquet) from the [public dataset](https://huggingface.co/datasets/DeCoDELab/RoboBuilder). All 16,850 simulation IDs were distinct, including 16,427 benchmark runs. We used the outcome labels from the authors. We did not rescore videos. Restrict attention to benchmark Cross and Cross+Print hand-ins with physical scores at levels 1 and 2. Those are the levels with linked benchmark attempts. Verify the matching robot ID and simulated success for each build.

| Test | Level 1 | Level 2 | Combined |
|---|---:|---:|---:|
| At least one real crossing | 30/39 | 19/28 | 49/67 |
| Earliest indexed attempt passes | 26/39 | 19/28 | 45/67 |
| Passes among recorded tries | 77/112 | 50/76 | 127/188 |
| Three passes among builds with three recorded tries | 23/36 | 14/22 | 37/58 |

The first and third rows reproduce [Table 23](https://arxiv.org/pdf/2611.23855v1#page=36). The second and fourth are our checks. Ordering uses the smallest recorded try index, which need not be zero. The three-try group is selected. All attempts on a design share one build. The file has 417 video rows across all activities. Three unmatched benchmark attempts belong to an exception described in [Table 13](https://arxiv.org/pdf/2611.23855v1#page=28). We excluded them.

Of the 18 original failures, the released redesign table marks 13 successes, two failures and three missing physical outcomes. We can verify **13 recorded recoveries** on the same courses. We cannot infer five additional measured failures. One extra redesign lies outside the 67. There is no randomized comparison with giving another agent equal time without the videos. Failed simulated candidates were generally left unbuilt. Real performance of that rejected pool remains unknown.

**One night with the drawings already finished.** The 67 builds contain 7,874 pieces. Apply the authors' [Table 11](https://arxiv.org/pdf/2611.23855v1#page=27) estimate of 43 seconds per piece and 30 minutes per build for fixes, resets and filming. A single sequential crew would need 459,182 seconds, about 127.6 hours. Even picking the shortest jobs first, at most nine fit in eight hours. These are attempts to test a design, with two sets of printed parts assumed ready. Times were extrapolated from one 125-piece example. A fixture, a different joining method or parallel crews could change this bound.

## How much RF design can already be automated?

There are three different achievements here. A system can search circuit geometries, operate the tools that lay out a whole board, or make and measure hardware. Evidence for one cannot certify the other two.

- **Printing.** [McKerricher and colleagues, 2017, Fig. 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC6444987/) measured a fully inkjet-printed inductor with self-resonance at 4 GHz. Its measured quality factor fell below simulation. They suspected resistance in the printed metal. In a [2019 RFID study, section V](https://pmc.ncbi.nlm.nih.gov/articles/PMC8886514/), a conventional tag was readily detected but responses from the printed samples were indistinguishable in that setup. Conductivity was one explanation, angle another. A perfect drawing cannot identify which occurred.
- **Inverse design.** The [2024 study of RF circuits, Fig. 7](https://pmc.ncbi.nlm.nih.gov/articles/PMC11685664/) reports 14.5–17.5 dB measured gain over 23.6–37.3 GHz in an amplifier using inverse-designed networks on a chip. [Source text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11685664/fullTextXML). A [July 2026 antenna paper, Figs. 8–9](https://www.mdpi.com/1424-8220/26/15/4687) measured an AI-optimized etched prototype. Its 24 and 72 MHz maximum resonance shifts came from eight simulated perturbations, separate from the laboratory comparison. [Source text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13468689/fullTextXML).
- **Whole-board automation.** [Heinrichs and colleagues, August 2026, pp. 1 and 4](https://arxiv.org/pdf/2608.31006#page=4) report a roughly two-hour RF design session using CST, ADS and KiCad. Engineers set objectives, reviewed and settled tradeoffs. Fabrication and measurement were pending. [RFBench, November 2026, p. 1](https://arxiv.org/pdf/2611.23410) reports 10,000 simulated layouts and a substantial gap even on simulator-based tests.
- **A physical loop.** [JARVIS, revised December 7, 2026, Figs. 11–12 and Table IV](https://arxiv.org/pdf/2611.26503#page=15) reports a first automated run of 2 h 39 min with 50.6 dB rejection at **60 Hz**. That is a low-frequency circuit. The arm was busy for 33 minutes, with substantial time in heating and cooling. Rehearsal caught an evaluation error before printing. A 25-point sweep missed the relevant dip and would have failed a good board. The agent refined the test. It proposed a subsequent design. The paper gives no production yield for a line building RF boards.

The evidence supports automation of some judgment previously exercised by specialists. It does not rank AI against expert teams at equal budgets for measured yield. A system that improves both the design and the scoring procedure needs an independent acceptance test.

## Three slots before morning

Assume an eight-hour night, three serial build-and-test opportunities of 160 minutes each, no queue and effectively free digital work. The clock is an illustration loosely scaled to the JARVIS run. It is not a measured cycle time for a microwave board.

Imagine an idealized resonance with an adjustable center x. The batch has a hidden shift +1 or −1 with equal probability. A unit works when |x + shift| ≤ 0.25 in normalized units. Two credible physical models predict opposite shifts. They agree on everything the engineer can see before a measurement. The first reading reveals the correct shift perfectly and in time to change the next layout. Compare expected accepted boards.

| Rule | Board 1 | Board 2 | Board 3 | Total |
|---|---:|---:|---:|---:|
| Average the two recommended settings and stay there | 0 | 0 | 0 | 0 |
| Commit to one model for the night | 0.5 | 0.5 | 0.5 | 1.5 |
| Use the first slot on a diagnostic coupon | 0 | 1 | 1 | 2 |
| Build a potentially useful board, measure it and adapt | 0.5 | 1 | 1 | 2.5 |
| Same rule, 80% chance the batch persists each time | 0.5 | 0.9 | 0.9 | 2.3 |
| Same rule, a fresh batch every time | 0.5 | 0.5 | 0.5 | 1.5 |
| A wider design can tolerate either shift | 1 | 1 | 1 | 3 |

**Use the models to score each proposed action in each possible world.** Averaging the two nominal answers gives the wrong objective here. At zero setting the mean error vanishes but every board misses. Averaging the probabilities of *passing* gives the correct expected score. Adding solvers that share the same mistaken material specification supplies no independent observation of this batch.

With the original tolerance the first board earns a half-unit in expectation at best because the two passing intervals do not intersect. The remaining two can earn at most one each. The adaptive plan attains both bounds. If an equally acceptable wider design exists, it eliminates this information requirement. The algebra says nothing about whether bandwidth, noise, efficiency, heat and size let an engineer build it. An in-line sensor, an inexpensive coupon in parallel or an existing supplier measurement could be even better than our three-slot menu.

## Who captures the value of a measurement?

The [earlier game](robot-game.md#when-the-buyer-chooses-its-starting-rate) priced information about bids. The [encounter simulator](world_kernel.md) represented observation and execution errors under supplied policies. Here code builds a sequence of local games. A lab and a buyer choose their own actions after considering what each can do later.

This is a separate stylized market. All numbers below are assumptions. Each order is one of three equally likely product families. Before quoting, both parties know the family, whether its current batch is characterized, and whether the bench is busy. Neither has private information about an unknown shift before the choice. Future orders are unknown.

1. A known family delivers 100 points for certain. An unknown family can be tried independently. It earns 100 with probability one half, otherwise zero. The diagnostic reading is available in either case. The buyer learns that family.
2. If available, the lab can decline or post a fee from 10 to 50 in steps of ten. It costs 15 to book the bench and it is then unavailable for the next order. The buyer sees the quote and chooses whether to pay. The fee is due even if handling fails. A booked job delivers with probability 0.9.
3. Under the **sealed** contract, the lab compensates inside its own fixture. Neither the delivered product nor a handling failure tells the buyer the setting. Under the **shared** contract the lab supplies the reading even if handling fails. The knowledge is reusable for this family. With probability 0.2 after each order, a publicly observed change of lot invalidates all readings together. Otherwise they remain valid.
4. Both maximize their own undiscounted expected points by the deadline. The lab receives fees less costs. The buyer receives deliveries less fees. Indifference favors buying, then the seller's lowest posted quote among tied outcomes, then declining to offer. A refused quote has the same consequences as no sale. There is no resale value or outside income.

| Exact 10,000-order solution, rounded | Sealed | Shared |
|---|---:|---:|
| Orders using the lab | 0.005% | 27.782% |
| Orders delivered | 78.567% | 89.678% |
| Buyer points per order | 78.56536 | 78.56531 |
| Lab points per order | 0.00107 | 6.94552 |

**The lab can profit by teaching its customer.** The buyer can already learn by attempting a unit alone. Paying for an opaque service costs the fee plus the lost chance to learn. Sharing lets the lab sell the immediate improvement without that penalty. It charges 40 points in the initial shared case, the full current advantage of 90 over 50. Output rises by about 11.1 percentage points while the buyer gets essentially the same value.

The result changes with the rules. These comparisons all use **100 orders**.

| Single change | Delivered, sealed → shared | Buyer points, sealed → shared |
|---|---:|---:|
| Base case | 78.15% → 89.40% | 77.96 → 77.96 |
| Buyer declines ties | 78.22% → 89.40% | 78.01 → 80.82 |
| Limit fees to 10 or 20 | 78.25% → 89.40% | 78.06 → 83.68 |
| Every order resets the lot | 70% → 70% | 50 → 50 |
| No downtime | 78.59% → 95.59% | 78.02 → 77.96 |

A public measurement that another firm can copy, a lab that can decline service permanently, a lab that knows a bad batch before quoting or a buyer that can infer the setting from the delivered board would change the game. If the quote reveals private information the present solver would need beliefs about the quoting policy. The table cannot establish how actual suppliers will behave.

## What makes the long game tractable

[Shannon's 1950 chess paper, pp. 4 and 7](https://gilkalai.wordpress.com/wp-content/uploads/2008/06/computerchess.pdf#page=4) already separated exhaustive search from evaluating positions. [Givan, Dean and Greig](https://ics.uci.edu/~dechter/courses/ics-295/fall-2019/papers/givan-dean-greig.pdf) studied reduced state descriptions for a single decision maker. [DeepStack, p. 6](https://arxiv.org/pdf/1701.01724#page=6) and [Brown and colleagues, p. 1](https://arxiv.org/pdf/1805.08195) explain why a public position alone may fail with hidden information. We borrow no learned game values.

Our [stage builder](order_game.py) generates the orders, quotations, replies, successes, failures, downtime and batch changes. Its nodes either choose by one player's payoff, take a weighted average, or add current rewards to a future state. Crucially the buyer acts *before* success is observed. Backward induction carries both payoffs. Minimizing the buyer's payoff at a seller node would be wrong here. A third coordinate counts bookings without affecting choices. Total points plus 15 per booking recover gross delivery value.

Three known-or-unknown flags and a busy flag give 16 possible states for each remaining horizon. The known shift's sign is irrelevant because its compensation is free. Past prices carry no commitments. Forgetting which families have measurements would be wrong even on the last busy order, when the unknown and known cases are worth 50 and 100 respectively. The lab always knows which families the buyer has characterized.

The two runs evaluate 361 and 321 distinct nodes per layer, respectively, over 10,000 orders. That is 6,820,000 node evaluations, including 1,900,000 player choices across possible states. These are repeated calculations across horizons, not independent observations or unique reachable histories. Only neighboring layers and a few checkpoints are kept. Integer numerators with common denominators preserve exact comparisons. Bit widths grow with the horizon. A dozen further independent flags would multiply the state count by 4,096. The method has no general escape from that growth.

### What Lean checks

[ResearchLab.Rollout](../../proofs/ResearchLab/Information/Rollout.lean) defines the stage operations for two payoff coordinates. `solve_relabel` preserves a stage's value under a change of state names. `compress` extends the equality to **any finite horizon** when the ordered local trees agree under the state mapping, including player, reward, probabilities and successor keys, and terminal rewards agree. Probability weights must be between zero and one for a probabilistic interpretation. This is a sufficient condition for this public sequential model. It cannot decide which facts can safely be omitted from the real world.

The [study application](../../proofs/Studies/Overnight.lean) proves `Studies.Overnight.count_irrelevant` for an unused audit counter and `robust_iff` for two opposite shifts of magnitude g. A common setting exists exactly when tolerance is at least g. `after_reading` checks cancellation once the shift is observed. In a reliable-service comparison, `ResearchLab.Rollout.fee_limit` subtracts the value of learning from the immediate 50-point improvement. `Studies.Overnight.renewal` gives a fee ceiling of ten when an extra known setting worth 50 persists with probability 0.8. The main table uses a fallible service and endogenous continuation values.

Lean proves these conditional results. The [tests](test_overnight.py) separately compare the compiler to unmerged histories in 288 state and horizon combinations, reproduce the fee example, test tie-breaking and contrast mutually beneficial decisions with zero-sum play. They also check the serial time budget against 1,053 small cases. There is no formal equivalence proof for the Python implementation, no private-information equilibrium search and no claim of machine discovery of the game rules.

## A test that could change the conclusion

Give separate teams a common specification and a blind set of material batches. Freeze the final measurement procedure with a reader independent of the design agent. Compare unrestricted simulation, one independent batch measurement, and physical feedback after one useful prototype. Allow a fourth team to widen tolerances or change the process. Charge all bench time, materials, calibration and human interventions. Randomly build some rejected designs. Test fresh assemblies on unseen lots and report first-pass yield per scheduled hour, alongside retries. Preserve prices, refusals and who saw each result before offering the next service.

If the wider design wins at matched cost and quality across unseen lots, measurement of that particular shift has ceased to be the bottleneck. If measurements transfer across orders, the commercial question becomes who can reuse them. The historical comparisons do not decide either issue.

## Replay

The [frozen release](../../releases/overnight-v1.json) pins the tested code, checks and all 18 inputs.

- `just verify-overnight` runs the [bench scenarios](overnight.py), 16 shorter games and tests from Git. [Results](overnight-results.json).
- `just verify-overnight-depth` recomputes [both long games](overnight-depth.json) offline. Allow about two minutes on the lab host.
- `just verify-overnight-data .local` checks 18 files in `.local/overnight/v1/` against the [ledger](overnight-inputs.json) and runs the [hardware analysis](overnight_evidence.py). It checks 74 passages or columns. The three tables share revision `55b80cf4`. Data, paper and authors' summaries of the same builds count as one evidence source.
- `just verify-proofs` checks the Lean files. [Lineage](../../frontier/lineage/overnight.json) records the assumptions, measurements and prior work.

The first searches used `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`, all years, abstract scope, newest first, four titles per query. Counts were 0, 1, 182, 3, 3, 2, 6, 1, 25, 1, then 0, 0, 0, 0, 3, 1, 0 for the RF extension.

```text
"Sketchpad" "Sutherland"
"VLSI" "multi-project" "fabrication"
"rapid prototyping" "stereolithography"
"autonomous" "impact" "energy absorption"
"self-driving" "mechanical" "3D printing"
"autonomous" "design" "fabrication" "testing" "robot"
"closed-loop" "CAD" "manufacturing"
"stochastic games" "bisimulation"
"Shapley" "stochastic games"
"robot" "autonomous" "engineering design"
"inverse design" "millimeter" "passive" "fabricated"
"mm-wave" "inverse design" "RF"
"antenna" "optimization" "measured" "inkjet"
"RF" "agent" "measured" "layout"
"surrogate" "antenna" "measurements" "fabricated"
"printed circuit board" "microwave" "inverse design"
"manufacturing" "robust" "microwave filter"
```

Screened arXiv IDs were 1908.10674, 2107.11090, 2407.06051, 1907.07535, 2607.28050, 2607.16631, 2606.13368, 2605.19748, 2309.07309, 2610.22149, 2604.01006, 2411.10107, 2303.05307, 2604.26948 and 2603.03837. PubMed IDs were 43090259, 42216988, 42160785, 41950748, 40901962, 40871745, 39685339, 39331854, 33337925, 38610443, 42590463 and 41963438. PubMed 42590463 supplied the antenna study. Live searches supplied the historical work, late preprints, hardware tables and game literature. This selected sample compares mechanisms and provides no adoption rate.
