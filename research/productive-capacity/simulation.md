# If we can simulate everything, what would drug discovery still cost?

**Start with the strong case.** An AI can write every program, create every training environment and improve its own policies. Suppose a fast physics solver is exact within its stated boundary. Now give it a second, much stronger ability, a reliable forecast of long-run benefit and harm in the people who will actually receive a treatment. That second grant could replace a great deal of waiting. The first one alone leaves open how often the second holds.

This is a thought experiment about decision quality, time and economic incentives. All scores below are invented and dimensionless. Clinical examples describe published outcomes.

## Can a better search deliver a worse answer?

An environment scores 1,000 choices. Ten are worth 100 points, the rest zero. It gets 999 exactly right. One worthless choice scores 101. Consider a uniform sample of distinct choices and pick the highest score. Every score of 100 or more appears successful.

| Choices considered | Appears successful | Winner actually good | Perfect check of top two | Perfect simulation |
|---:|---:|---:|---:|---:|
| 1 | 1.10% | 1.00% | 1.00% | 1.00% |
| 100 | 68.81% | 58.81% | 65.31% | 65.31% |
| 200 | 91.53% | 71.53% | 89.38% | 89.38% |
| 500 | 99.95% | 49.95% | 99.91% | 99.91% |
| 1,000 | 100% | 0% | 100% | 100% |

For sample size `n` the winning choice works on `C(999,n) − C(989,n)` of `C(1000,n)` menus. It needs at least one good choice and no false winner. With one false winner, a perfect external check of two finalists recovers any good choice present. With **two** false winners it fails on the full menu. Generating many versions of the same mistaken environment need not produce new evidence. A buyer could hold back a known good option or check more finalists.

This mechanism is related to [Gao, Schulman and Hilton](https://arxiv.org/abs/2210.10760), who use another model as the reference in a synthetic reward study. Uniform sampling is not a model of all reinforcement learning. The [paired robot comparison](sim-choice.md) checks when additional options helped or hurt on physical jobs. Neither is a measurement of clinical success.

## When is a simulation good enough?

If the chosen policy’s simulated value exceeds its real value by at most `a`, and a rival’s real value exceeds its simulation by at most `b`, a simulated winner loses at most `a + b` to that rival. A simulated lead strictly greater than that sum guarantees a real win. With a tie at 98, real scores of 96 and 100 attain the bound with two errors of two. To cover **any** rival after searching, these guarantees must survive selection across the alternatives in question. An average validation error cannot do that job.

The [Lean results](../../proofs/ResearchLab/Economics/Autonomy.lean) are `ResearchLab.Autonomy.transfer` and `separates` for integer scores on a common scale. [Studies.Autonomy.outlier](../../proofs/Studies/Autonomy.lean) checks `actual` and `proxy` on all 1,000 choices and `tight` checks the tie. The fractions above come from exact counts in [Python](autonomy.py). [Enumeration](test_autonomy.py) independently checks 18,778 small samples including ties, no good choice and several false winners.

[Kochkov and colleagues, pp. 1, 5, 7](https://arxiv.org/pdf/2102.01010#page=1) report about 40–80 times faster computation in specific two-dimensional turbulence comparisons. Hardware, baseline solver, scale and accuracy target matter. That is evidence for accelerating a defined physical computation. It leaves the size of a clinical prediction error undetermined.

## Where did time actually go?

[Pfizer’s Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC12272314/#cpt3636-tbl-0002) estimates savings from model-informed development in a typical year during 2021–23. The paper separates work avoided from time removed on a program’s schedule.

| Programs or stage records | Count | Overall months saved | Cycle months saved |
|---|---:|---:|---:|
| Early | 11 | 51 | 33 |
| Late | 31 | 679 | 221 |
| Total | 42 | 730 | 254 |
| Within early, oncology only | 4 | 12 | 12 |
| Within late, oncology only | 5 | 76 | 0 |

Five late oncology programs saved an estimated **76 months of work and zero months of schedule**. Parallel work can absorb a large saving. The totals are sums across programs. A single program did not reach patients 254 months earlier. These are company estimates with counterfactual assumptions, without randomized assignment or attribution to generative AI.

The abstract quotes about ten months per program. Pooled cycle time divided by the table’s count is **6.05**. Adding the two stage means gives **10.13**, a possible reconciliation if a representative program experiences both stages. The table does not pair these groups or say that every early entrant reaches the late group. Retain both calculations. The [XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12272314/fullTextXML) is the same report, counted once.

## What might still require independent observations?

* [Haque and colleagues](https://pubmed.ncbi.nlm.nih.gov/42874241/) identified 129 AI-enabled assets from 69 companies already in clinical testing by March 1, 2026. Five had entered or completed Phase 3. The abstract gives 24 Phase 2 completions and 18.9%, whereas 24/129 is 18.6%. The reported 19.5% Phase 2 success statistic is a different quantity. [An earlier analysis](https://pubmed.ncbi.nlm.nih.gov/38692505/) reported about 40% on a limited AI-native sample. Cohorts, risk sets, observation times and definitions differ. We cannot infer a decline or the success probability of a new idea.
* [Xu and colleagues](https://pubmed.ncbi.nlm.nih.gov/40461817/) describe a randomized Phase 2a study of an AI-discovered treatment with a 12-week safety endpoint. A short trial can answer a real question while leaving longer-term benefit unsettled.
* [ACCELERATE](https://pubmed.ncbi.nlm.nih.gov/28514624/) recorded improved lipid measures but similar clinical event rates among 12,092 participants, hazard ratio 1.01 (95% interval 0.91–1.11) over median follow-up of 26 months. [Liu and colleagues](https://pubmed.ncbi.nlm.nih.gov/38583175/) found demonstrated survival or quality-of-life benefit for 20 of 46 cancer indications with longer follow-up after accelerated approval, with seven still ongoing. Unresolved outcomes are distinct from confirmed failures. These two historical comparisons concern endpoints and are independent of AI attribution.
* [FDA M15, June 2026, pp. 9 and 14](https://www.fda.gov/media/184747/download#page=14) discusses consequences of a wrong decision and external validation with independent data. The strength of evidence depends on intended use.

## If even validation becomes cheap

If credible predictions cover every relevant population and consequence, the information constraint recedes. Previously unprofitable small groups could justify attention. More options can raise demand for care, shift bargaining toward payers or owners of patient access and reduce the price of competing treatments. Production, delivery and follow-up may all improve too. None of those responses is inevitable.

A prospective economic test would freeze a cohort before decisions. Follow all starts including abandonment, elapsed days, spend, outcome availability and changes in patient benefit. A sponsor can show successes selectively. Preserve the audit cohort independently and track whose outcomes remain missing when adoption itself changes. Compare reductions in work, time to access and long-term outcomes separately. A reliable result across genuinely different settings would justify relaxing the information constraint there.

## Checks

`just verify-autonomy` verifies [the counts and stage arithmetic](autonomy.json). `just verify-autonomy-data .local` reconstructs Table 2 by stage, reconciles all therapeutic areas and verifies the [shared source ledger](autonomy-files.json). `just verify-proofs` checks the score theorems and [four selected values](../../proofs/CheckAutonomy.lean). See [the evidence graph](../../frontier/lineage/simulation.json) and [the other thought experiments](autonomy.md).
