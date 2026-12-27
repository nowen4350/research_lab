# What changes if engineering applications cost almost nothing?

**In one California competition, at least 33 of the 52 projects that failed already earned every available engineering design point.** The engineering work may still get cheaper. That alone cannot improve those 33 scores. Any advantage that all bidders share can disappear from the ranking.

For a developer this changes what to buy next. If a team has already earned full credit, check whether an actual customer, a suitable site or available transmission can change the outcome before paying to generate more designs. For an operator, measure completed projects per review hour and delivered capacity by date. A flood of cheap applications could make the first measure worse even as each document takes less time.

## How many losing bids were already at the ceiling?

Use CAISO’s [Cluster 15 scoring report, pp. 5–6](https://www.caiso.com/documents/summary-of-cluster-15-intake-scoring-results.pdf#page=5). The design component earned up to 50 sub-points at 50% completion. The viability weight was 35%. The plan required a professional engineer’s stamp. All remaining components add nonnegative points. Therefore a top design contributes 17.5 points on its own and cannot appear in a total score bin ending at 15 or below.

The operator gives separate design totals and pass/fail charts. It does not give their joint distribution. Here is what we can recover without assuming that engineering scores and commercial support are independent.

| Cluster 15 applications scored | Full capacity delivery | Energy only, reimbursable |
|---|---:|---:|
| Total | 171 | 59 |
| At maximum design credit | 130 | 39 |
| Failed to advance to validation | 52 | 15 |
| Failed, total score in bins up to 15 | 12 | 11 |
| Passed, total score in bins up to 15 | 22 | 6 |
| Passes that could contain maximum designs | 97 | 38 |
| **Failures already at maximum** | **33–40** | **1–4** |
| Failed applications with any room for a design score increase | 12–19 | 11–14 |

For the first group, 119 passed. At most 119 − 22 = 97 passing projects can contain the 130 top designs. That leaves at least **33** among failures. At most 52 − 12 = **40** could be there. These limits are exact under the displayed restrictions. More detail on the other scoring components or individual projects could narrow them. Allowing one additional eligible passer lowers the minimum by one.

[Figures 6 and 9](https://www.caiso.com/documents/summary-of-cluster-15-intake-scoring-results.pdf#page=9) supply the first group and [figures 13–17 and the accompanying text](https://www.caiso.com/documents/summary-of-cluster-15-intake-scoring-results.pdf#page=15) the second. The energy-only pass chart jumps from 5–10 to 15–20. We checked every bar against the archived chart and both totals. The 15–20 bin can contain designs at or below the maximum.

This difference matters. For at most **19 of 52** failed full capacity projects, better design work could increase that project's own design score. For at least **11 of 15** failed energy-only projects, it could. Neither statement guarantees a change of decision. The program ranked bids under capacity limits by constraint. [Page 13](https://www.caiso.com/documents/summary-of-cluster-15-intake-scoring-results.pdf#page=13) reports resolution of three ties by distribution factors. The sealed-bid fallback was unnecessary. If everyone reaches 17.5, other criteria and tie rules determine relative standing with the same applicants. Costs, physical design quality and the number applying could all change.

## Follow projects past the paperwork

In the [CAISO report](https://www.caiso.com/library/public-queue-report) downloaded 27 December 2026, we read 2,278 active, completed or withdrawn positions. Take all 335 unique queue positions in C08–C10, with queue dates in 2015–17. These three older clusters allow eight years of follow-up. We selected them after inspecting the tables. Their rules and projects differ from Cluster 15.

| December status | All 335 | Both study fields marked Complete |
|---|---:|---:|
| Completed | 53 | 53 |
| Active | 32 | 32 |
| Withdrawn | 250 | 52 |
| Total | 335 | 137 |

The two fields cover system impact or phase I and facilities or phase II. Of the 53 completed positions, **six** show actual online dates within five calendar years of the queue date and **24** within eight. Seven lack dates. Counting all seven as early gives upper counts of 13 and 31 respectively among these completed positions. The six show **378 MW** of net grid capacity and the 24 show **3,815 MW**. These are nameplate-like project records. Firm output during a particular hour requires more information.

This is a snapshot by queue position. It cannot identify duplicate business plans, replacement positions, actual hourly dispatch or the causal effect of a faster study. Some withdrawals may reflect useful screening. The older cohorts supply no probability for a Cluster 15 developer.

## China also has several clocks

The [NDRC grid access measures](https://zfxxgk.ndrc.gov.cn/wap/iteminfo.jsp?id=20682), in our reading of articles 9–14, 22, 25 and 34, take effect **1 January 2027**. Article 9 specifies a reply to a design submission within five working days, two for distributed new energy. After acceptance, article 10 gives a separate written review deadline. Examples include 40 working days for at least 500 kV and ten for distributed new energy at 35 kV or below. Land or planning constraints can force a redesign. Inspection has another clock after construction conditions are met.

Article 22 calls for online processing and progress tracking. Article 25 calls for quarterly reports to authorities. Neither establishes that a public cohort of all applicants exists. This is a comparison of institutional stages, without an estimate of Chinese delivery rates or an assumption that each deadline is new. For a comparison, match voltage, project scope and vintage and record rejected submissions, elapsed time to acceptance, redesign, actual energization and capacity delivered at the requested hour in both countries. Measuring only accepted applications rewards an operator for delaying acceptance.

## When more review capacity yields less output

This is a separate game about scarce review time. **CAISO does not run the lottery below.** Use it for a queue where multiple applicants clear a minimum screen but reviewers cannot observe which plans will finish.

There are h existing applications already committed and m further candidates. Each candidate sees the review budget k, the committed count and all payoffs before deciding simultaneously whether to apply once. Each spends c whether successful or not. Each approval is worth v privately, including any option to delay the project. Each candidate is risk neutral. Uniform admission gives each of j applications probability min(1, k/j). The reviewer cannot discriminate among them. No resale, repeat applications or cost to change the review budget is modeled.

With positive c and entry on ties the unique pure equilibrium **count** is

    n = 0                                      if c > v
    n = min(m, max(0, floor(k v / c) − h))      otherwise.

An entrant must cover cost at h + n and an outsider must lose by joining at h + n + 1. Multiple sets of firms can satisfy these conditions. If the two groups finish with probabilities a and b when admitted, expected completed projects are

    min(1, k / (h + n)) × (a h + b n).

Independence across projects is unnecessary for this expectation. Completion probabilities are conditional on admission and assumed invariant to congestion after review.

### A stress test at one thousandth the cost

Take 100 committed candidates, 10,000 potential entrants and value 1,000 per approval. Each additional application costs 1,000 for office work plus 100 for everything else. Cut the first term to one. For illustration a = 80% and b = 10%. These are deliberately different and have no calibration to California. All values are common units.

| Cost | Places | Additional applications | Expected finished |
|---:|---:|---:|---:|
| 1,100 | 100 | 0 | 80.00 |
| 101 | 100 | 890 | 17.07 |
| 101 | 200 | 1,880 | 27.07 |
| 101 | 729 | 7,117 | 79.97 |
| 101 | 730 | 7,127 | 80.07 |

The first recovery is at **730 reviews**. If a fraction u of review time also falls by 99.9% with fixed staff and no extra work, capacity becomes floor(100 / (1 − 0.999u)). Recovery takes exposure of at least **86.39%** of review time. At 90% exposure the budget covers 991 reviews and about 106 projects finish. Computation, verification, financing, construction and review costs must be added to judge net benefits.

### What reverses the result?

- **Better projects.** With 200 places and the same entry, the new group needs at least 89/235 or 37.87% completion for recovery. If its quality matches the existing group, 160 finish.
- **Reward delivered work.** If the new group values an approval at only 125, proportional to its relative completion rate, 147 apply and about 76.68 finish. At a value of 100 no additional candidates apply.
- **Better screening.** If reviewers can identify and prioritize the committed high-quality group, the new entrants see just 100 residual places. They send 990 applications and expected completions rise to 90. Blindly favoring incumbents would fail if the new applicants were better.
- **Physical limits.** A separate construction cap or shortage of equipment can absorb gains even after review improves. No conversion to national GDP or conflict probabilities follows.

The test is whether cheap preparation increases applications per available review, changes the quality of marginal applicants and alters completions by a fixed deadline. Compare jurisdictions that speed both sides with ones that speed preparation only. Record paid verification and rejected attempts. The [trade response study](../capital-worlds/reply.md) has a related selection problem. Changes in who enters can reverse what we infer from observed outcomes.

## Checks

Run `just verify-queue-entry` for [the calculation](queue_entry.py), [public inputs](queue_entry.json) and [tests](test_queue_entry.py). Run `just verify-queue-entry-data .local` with three private files in `.local/entry-grid/v1/`. It checks the digests, text probes, chart bar heights and project rows. Both the [workbook](https://www.caiso.com/documents/publicqueuereport.xlsx) and its landing page change. See [dependencies](../../frontier/lineage/queue-entry.json).

Run `just verify-proofs`. [Studies.QueueEntry](../../proofs/Studies/QueueEntry.lean) uses [ResearchLab.Exposure.interval and endpoints](../../proofs/ResearchLab/Economics/Exposure.lean) to prove `full_range`, `energy_range` and `endpoints_possible` in project counts. The [input check](../../proofs/CheckQueueEntry.lean) matches the six margins to Git. The [general equilibrium count proof](../../proofs/ResearchLab/Economics/FreeEntry.lean), `ResearchLab.FreeEntry.solve`, uses natural counts and positive integral cost in common units. `Studies.QueueEntry.entry_change` checks the two entry counts when reviews double. The probabilities of completion and empirical mapping remain assumptions.

Exploratory on 27 December 2026. One pass on the two groups in one competition and three older clusters. Local searches used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, abstract scope, newest first, all dates, four results per query. `"interconnection queues"` and `"interconnection queue"` returned three and five hits. [Heidari 2609.10455](https://arxiv.org/abs/2609.10455), read at abstract level, addresses withdrawal cascades. We do not use its numerical estimates. No hits for `"queue" speculative interconnection` or `"congestion" "free entry" market`. Screening searches for generation entry, job applications and application costs returned 3, 16 and 2 hits. The national workbook could not be downloaded. The Midwest queue had sparse post-agreement fields. Neither enters the estimates.

[Release queue-entry-v1](../../releases/queue-entry-v1.json) pins this calculation. Run `just replay queue-entry-v1 queue-entry`, `just replay queue-entry-v1 queue-entry-data`, `just replay queue-entry-v1 cached-queue-entry proofs/.lake/packages` and `just replay queue-entry-v1 knowledge` with the pinned environment and inputs.
