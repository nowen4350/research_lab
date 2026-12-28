# What changes when design gets cheap and reports can be wrong?

Two results matter for the US–China production model.

1. **A different design can open a supplier route.** In a NASA comparison, none of four human iterations met a mass and vibration screen with a quote. Two generated designs did. One took three days to manufacture. Giving the same four drawings to the buyer sooner would still leave no qualifying quote.
2. **A second warning can add almost no information.** In a 621-frame print log, requiring both warnings raised the fraction of flagged frames with the raised nozzle setting from 76.15% to 76.24%. Treating the warnings as independent within each setting changed the sign of a hypothetical review decision.

Both come from exploratory reanalysis. A new route can change industrial capacity only if someone can produce and qualify the part. A second report can change a decision only through what it tells the recipient. The [code](world_check.py) lets us change those two assumptions separately.

## When a drawing opens a route

NASA's [EXCITE Tip/Tilt bracket study, pp. 3–6](https://ntrs.nasa.gov/api/citations/20220012523/downloads/McClelland-Generative%20Design%20SPIE%202022.pdf#page=3) gives an unusually useful comparison. The team gave expert engineers and generative design software the same bracket problem. Two engineers spent two days on the human designs. One engineer spent about 30 minutes specifying the problem for roughly an hour of computation. The paper reports 31 iterations for each generated route. This is constrained engineering optimization. There is no estimate here of a language model's productivity.

I screened the [six columns of Table 1](https://ntrs.nasa.gov/api/citations/20220012523/downloads/McClelland-Generative%20Design%20SPIE%202022.pdf#page=4) at their displayed precision. Require mass at most the 200 g target, first mode above 100 Hz and a fabrication quote. Keep holes, interfaces, clearances, launch loads and qualification as separate requirements. A week is an extra lab deadline. Three weeks count as 21 days.

| Design | g | Predicted Hz | Quoted fabrication | Clears screen |
|---|---:|---:|---|---|
| Human 1 | 590 | 137 | $1,700 in 3 weeks | No |
| Human 2 | 180 | 37 | None | No |
| Human 3 | 270 | 65 | None | No |
| Human 4 | 180 | 108 | None | No |
| Generated, machining | 200 | 147 | $1,000 in 3 days | Yes |
| Generated, additive | 200 | 177 | $2,000 in 3 weeks | Yes |

The fourth human design separates the engineering screen from the supplier decision. One acceptable offer for it would erase the zero. Tightening the mass cap to 199 g would also erase the difference at reported precision. No quote in this exercise does not establish that no supplier anywhere could make it. The columns reflect different searches with unequal iteration budgets and correlated designs. A ratio of pass rates would be misleading.

**Physical checks changed the ranking.** NASA fabricated four variants and selectively tested them. The [measurements in Table 2](https://ntrs.nasa.gov/api/citations/20220012523/downloads/McClelland-Generative%20Design%20SPIE%202022.pdf#page=6) refer to variants, including two materials for one additive design. The blanks are missing tests.

| Variant | Fabrication | Predicted → measured first mode, Hz | Predicted → measured yield load, N |
|---|---|---|---|
| Five-axis machining | 3 weeks | 133 → 137 | — |
| Three-axis machining | 3 days | 147 → 152 | 2,564 → 7,424 |
| Additive AlSi10Mg | 3 weeks | 177 → 178 | 1,744 → 5,823 |
| Additive A6061 | 3 weeks | 183 → — | 3,454 → 6,139 |

The mode errors where measured were just 4, 5 and 1 Hz. A buyer who tested only the predicted load leader among the three with paired loads would have missed the fastest variant and the highest observed load. Including the second-ranked candidate increased the best measured load by **1,285 N**. This retrospective comparison says nothing about safe design limits or how often rankings reverse.

**Give the supplier a move.** The buyer sees the quotes and selects the cheapest qualifying route once. Allow a supplier to withdraw the machining slot. At 21 days, early notice switches the buyer to the $2,000 additive route. After commitment, the same withdrawal leaves a failed order if the buyer cannot rebook. At seven days even early notice leaves no acceptable offer. These are timing scenarios. The historical suppliers made the parts.

For a factory, budget separately for requirements, search, first article, rework, qualification and repeat production. NASA's [2024 slides, pp. 8–9 and 25](https://ntrs.nasa.gov/api/citations/20240008532/downloads/MCClelland%20Presentation.pdf#page=25) identify stakeholder requirements as the longest calendar step in that workflow. A winning prototype does not measure accepted units per scheduled hour. The next experiment should hold problem, tolerances, machine access and test budget fixed. Randomize which teams can generate alternative geometries. Record refusals, time to first accepted part, test failures, setups, scrap and accepted units in an equal length follow-on lot. Count a new route only after an independent shop accepts it. If the benefit disappears with equal search time or fails in repeat lots, reduce the modeled capacity gain accordingly.

## How much does a second warning buy?

[Brion and Pattinson, 2022, Fig. 4c](https://www.nature.com/articles/s41467-022-31985-y#Fig4) ran a printer with a raised nozzle offset for part of **one print**, without online corrections. A large gap and low material flow can leave similar visible traces. Their network shares an image-processing backbone across outputs. Two indications can have one physical cause.

I used the [published figure data](https://pmc-oa-opendata.s3.amazonaws.com/PMC9378646.1/41467_2022_31985_MOESM8_ESM.zip) to ask a narrower question. If an analyst wants to find frames with a logged offset of 0.28 mm instead of 0, should a low-flow signal also need confirmation by the high-offset signal? The target is the recorded setting. A low-flow label here is a clue to that setting. It does not establish a second mechanical fault. Read classes 0, 1 and 2 as low, good and high following the plotted series.

| Raw signals in Fig. 4c | Offset raised | Baseline | Raised among flags |
|---|---:|---:|---:|
| All frames | 300 | 321 | 48.31% |
| High offset | 236 | 143 | 62.27% |
| Low flow | 249 | 78 | 76.15% |
| Both | 215 | 67 | 76.24% |
| Low flow without high offset | 34 | 11 | 75.56% |

Requiring both drops 34 hits to avoid 11 false flags. Its gain over low flow alone is positive when a false flag costs more than 34/11 times a hit's value. Its gain over skipping review is positive below 215/67. **Only between 3.091 and 3.209 does requiring both beat both of those alternatives.** This compares three preselected review rules, with ties at the exact endpoints. It does not optimize all possible rules.

Take one point per true frame reviewed and a four-point loss per false one. I chose that ratio after seeing the data to expose a decision change. No review scores zero. For both signals, multiplying the two marginal rates within each offset setting predicts 195.88 true and 34.75 false pairs. The implied score is **+56.89**. The observed score is **215 − 4 × 67 = −53**. The independent model predicts only 230.63 pairs against the observed 282. The extra false pairs matter more than the extra true ones. Low flow alone scores −63.

**Changing what the reader sees changes the result.** The published filtered outputs run at different times. At each raw timestamp take the last filtered value from each series already available, with an illustrative extra delay. Exclude the prefix where either value is absent. Count decisions once per retained raw timestamp.

| Delay in seconds | Retained frames | Raised | Low flow, hits / false | Both, hits / false |
|---:|---:|---:|---:|---:|
| 0 | 609 | 300 | 260 / 0 | 210 / 0 |
| 1 | 607 | 300 | 260 / 0 | 210 / 0 |
| 6 | 598 | 300 | 251 / 9 | 201 / 9 |
| 12 | 588 | 300 | 241 / 19 | 191 / 19 |

The second requirement now loses 50 hits and prevents zero false flags in every row. The series use the publisher's timestamps as availability times. Overlapping predictions, one contiguous raised interval and repeated values make ordinary independent-frame confidence intervals inappropriate. This replay cannot identify what the machine would have printed after a corrective action. Measure the next outcome on independent prints split by printer and geometry, with the full delay to actual actuation.

There are two useful denominator checks.

- The four confusion matrices in Fig. 2c each cover **94,629 test images**, separate from the 621-frame trace. The correct counts are 82,378, 81,784, 80,876 and 74,107. With those margins on a common set, all four can be right on as few as 35,258 or as many as 74,107 images (37.26–78.31%). Disjoint mistakes attain the lower end and nested mistakes the upper. This uses only the four correctness counts. The [paper, pp. 5 and 11](https://api.repository.cam.ac.uk/server/api/core/bitstreams/87b39386-6f56-4423-b8e6-96a6e1014643/content#page=5) reports 84.3% overall across parameters. That number cannot serve as joint accuracy.
- In the separate [six-spanner demonstration, Fig. 4e](https://www.nature.com/articles/s41467-022-31985-y#Fig4), all three corrected prints completed. Two of three uncorrected prints completed with poor surfaces. One detached. Corrections could also occur when unnecessary. Completion, dimensional acceptance and sustained production are different outcomes. See our [robot recovery study](../productive-capacity/robotics.md) for the cost of trading one failure for another.

## What can be proved before pairing the records?

Suppose a historical audit gives the numbers of each flag in both truth strata of the **same population**. We can also count how often the two messages coincide without matching every pair to the hidden fact. What additional evidence is indispensable?

For each stratum with size `n` and marginal flag counts `a,b`, the overlap ranges from `L = max(0,a+b−n)` to `H = min(a,b)`. Let `K` count pairs and `x` count true pairs. Then

```text
max(L_true, K − H_false) ≤ x ≤ min(H_true, K − L_false)
```

An empty interval rejects the supplied counts. Every integer in a nonempty interval can occur. At nonnegative integer gain `g` and cost `c`, review is strictly profitable for every matching table exactly when the interval is nonempty and its lower endpoint satisfies `g x > c (K − x)`. Rational payoffs can be scaled to integers. [Corroboration.range_iff, sharp and robust_iff](../../proofs/ResearchLab/Economics/Corroboration.lean) prove both directions, including feasibility.

In the printer example, hide the pairing to truth, keep the flag margins and give the model only K = 282 extra. The [Lean application](../../proofs/Studies/WorldSignals.lean) proves the following.

- `Studies.WorldSignals.printer_range` allows exactly 204–236 true pairs. Conditioning on the pair count alone shrinks the possible precision to 72.34–83.69%.
- `printer_gain` requires at least 226 at the four-point penalty. With 215 observed the rule loses. The count of pairs alone cannot decide this case.
- `printer_robust` certifies a strict gain under all compatible tables exactly when `78 c < 204 g`. With a two-point penalty there is enough information to decide without detailed linkage.

These are finite population statements. The source replay checks the numbers passed to Lean. Lean checks the implications. No theorem licenses carrying the rates into another factory or a crisis.

**An example where one extra count suffices.** In a synthetic million inspections, 10,000 items have a fault. Each detector flags 9,000 true and 9,900 false. Conditional independence implies 98.79% true among double flags. Copying one report implies 47.62%. Arbitrary dependence permits 44.69–100%. Yet observing 8,199 double flags alone forces at least 8,000 true, or 97.57%. `Studies.WorldSignals.identified` gives the exact range. `majority` proves a strict majority under every compatible table exactly for totals from 8,000 through 15,999. This example motivates collecting a cheap cross-count before commissioning another audit.

## What the Cold War records change

A policy document reveals which distinctions an institution considered. It cannot tell us how often a crisis will follow each branch. I mapped four RAND publications, two NATO strategies and an incident review into the same decision process.

| Source | What belongs in the model | What could distinguish rival accounts |
|---|---|---|
| [Kahn and Mann, 1956](https://www.rand.org/pubs/research_memoranda/RM1829-1.html), abstract | Uncertainty and choices by both parties | Compare a fixed rival policy with a rival who adjusts after disclosure |
| [Wohlstetter, 1958](https://www.rand.org/pubs/papers/P1472.html) | Response depends on what remains possible after a shock | Compare promised capacity with the capacity left to execute the promise |
| [NATO MC 14/2, 1957, pp. 11 and 15–16](https://www.nato.int/content/dam/nato/webready/documents/Archives/stratdoc/eng/a570523a.pdf#page=15) | Known, prolonged Soviet involvement and uncertain sponsorship lead to different contemplated responses | Record when attribution became available to each decision maker |
| [NATO MC 14/3, adopted 1967, issued 1968, pp. 12 and 14–15](https://www.nato.int/content/dam/nato/webready/documents/Archives/stratdoc/eng/a680116a.pdf#page=14) | Direct defence, deliberate escalation and general nuclear response form a menu. The text explicitly values uncertainty about the choice | Compare a known rule with several possible response rules. No mandatory sequence is assumed |
| [Frederick, Cozad and Stark, 2023, pp. 23–24](https://www.rand.org/content/dam/rand/pubs/research_reports/RRA2800/RRA2807-1/RAND_RRA2807-1.pdf#page=23) | An unintended act and a deliberate act that the recipient interprets differently require separate histories | Compare the sender's record, the actual event and the recipient's contemporaneous perception |
| [Evans et al., 2024, summary p. 6](https://www.rand.org/content/dam/rand/pubs/research_reports/RRA1700/RRA1743-2/RAND_RRA1743-2.pdf#page=6) | Delays and misinterpretation matter across the Cuban, Sino-Soviet and Taiwan Strait cases | Separate event, receipt, recognition and decision times. Freeze what the recipient could know at each turn |
| [GAO, 1981, p. 23](https://www.gao.gov/assets/masad-81-30.pdf#page=23) | On 9 November 1979, test data entered live processing. On 3 and 6 June 1980 a component sent erroneous information to several command posts | Compare original observations with the records at multiple destinations |

The GAO cases give a falsifiable structural distinction. The first can survive a perfect downstream relay. The second can survive perfect separation of test data. A single scalar error rate loses this difference.

The [two-actor replay](world_check.py) runs six histories separately. A deliberate signal, a routine act misread, an unintended physical change, a test input and a shared relay error all produce the same two messages and trigger the same review. A quiet control produces neither. Isolating the test input removes only its history from review. Repairing the relay removes only the relay history. Applying both still leaves three explanations. We assign **no probabilities** across these constructed histories. The review rule is ours. It does not reconstruct NATO conduct or estimate conflict risk.

A US–China test can use export controls. Retain separately a policy announcement, a license decision, a supplier's private willingness to fill the order, physical shipment and two later reports. A press account copied from customs data adds no second shipment. Preserve shared provenance. Freeze information at the buyer's order date. Compare a model that takes announced restrictions literally with one that separates administrative delay, refusal, rerouting and delivery. Score on later physical quantities and missed delivery dates. A firm might refuse to quote at all, so log attempts and refusals alongside successful orders.

## Running a large model

Use the [encounter guide](world_kernel.md) to carry local state, common shocks and actors through observation, intention, execution, transition and reporting. The agent sees its identity and signal. After an event, send the next actor only what it can see. Keep hidden fields for scoring. The [small models study](../productive-capacity/worlds.md#how-small-models-compose) supplies the timing convention. The [rival bid study](robot-game.md) illustrates where to solve for strategies. The [Taiwan example](../leverage/taiwan.md#a-response-learned-too-late) shows why the time at which a response is learned matters.

The supplied rules can use conditional counts or exact weights. Enumerate small components to check a simulation. For large runs, stream events, accumulate the required counts, share a shock over its real scope and update only affected state. Merge histories only if they leave the same future observations and outcome laws under every strategy compared. Recompute incentives when the intervention changes a rival's best response. There is no general equilibrium solver in this implementation.

On the PN51, 32 machines over 31,250 shifts produced 1,000,000 dependent encounters in 14.038 seconds with 32,536 KiB peak process memory in one run. There were 698,084 nonattempts, 189,421 failed attempts and 112,495 repairs. The retained summary had ten count cells. This times a small fixed population, one shared shock per shift and persistent damage. It supplies no throughput guarantee for a million strategic actors. The [open composition test](../../frontier/questions.md) still requires frozen time and firm holdouts.

## Checks

Run `just verify-world-check` from Git for the [computed values](world-results.json), [encounter tests](test_world_kernel.py) and [application tests](test_world_check.py). Run `just verify-world-check-data .local` with the twelve [source records](world-evidence.json) under `.local/world-check/v1/`. The replay checks 43 passages, hashes both embedded NASA tables and recomputes counts from seven CSVs. The NASA table transcription is manual. The image hashes identify the tables for review. Run `just verify-proofs` for the [declaration checks](../../proofs/CheckWorldSignals.lean). The [guide](world_kernel.md#compare-count-and-replay) gives the separate timing command.

The [pinned release](../../releases/world-check-v1.json) records the tested Git revision and twelve input digests. Run `just replay world-check-v1 world-check` for the original public checks, `just replay world-check-v1 world-check-data` with the private archive and `just replay world-check-v1 knowledge` for the original graph.

The evidence archive contains five full PDFs, the publisher's source archive and six short receipts. RAND and GAO blocked full local archival downloads. The 1956 RAND item was available as an abstract. The Nature HTML receipt supplements the full Cambridge PDF where local page extraction failed. The summary, primary source, data file and later slides are linked as overlapping evidence. There is one NASA design comparison and one printer study.

The local search used `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`, abstract scope, all years, newest first and four results per query. These six queries returned zero.

```text
"RAND" "brinkmanship"
"flexible response" "NATO"
"NORAD" "false alarms"
"evolved structures" "NASA"
"machine learning" "injection molding" "experimental validation"
"deep reinforcement learning" "3D printing" "closed-loop"
```

`"generative design" "fabricated" "experimental"` returned two titles (PubMed identifiers 42041519 and 35334659). `"additive manufacturing" "defects" "closed-loop" "machine learning"` returned nine. The four titles screened were 42921828, 42812903, 42513827 and 41900718. No local title supplied a quantitative premise. I followed up through the publishers and archives above. This is a targeted case study. Selection of cases, the score, warning comparison and delay checks are exploratory.
