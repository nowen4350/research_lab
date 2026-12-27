# Who gains when software improvements travel between factories?

**I lean toward China for additional physical output when a useful improvement runs cheaply across many existing lines.** The strongest evidence is the quantity already made there. The best reason to hesitate is the gap between the plants we can study closely and the rest of the industry. The direction changes inside two real production comparisons. None of the production figures measures the causal effect of AI.

Assume software can be written and integrated at no cost. Deployment, runtime, qualification, orders and materials still matter. During each observation window, let the realized improvement be additional accepted units per baseline unit after those constraints. A computer that can run more trials need not increase this rate.

## Two reversals

Start with a group where the US would gain more output. Give the rest of each industry the same fraction w of its own country's initial gain per baseline unit. A producer outside the starting group can benefit by deploying the same program or by finding an equally useful alternative. The comparison says nothing about how many firms have to do this.

| Experiment | US initially | China initially | Equalizing w | Check just beyond it |
|---|---:|---:|---:|---|
| [Three automakers](automakers.md), +1% in both countries, Jan–Oct 2026 | 25,701 vehicles | 16,935 vehicles | **4.77%** | At 5%, China adds 29,295 vs 28,864 in the US |
| [Electric steelmaking](../production-graph/steelgraph.md), +1% US and +0.5% China, 2024 | 570,810 t | 512,601 t | **1.36%** | At 2%, China adds 602,859 vs 575,294 in the US |

The rightmost column means the rest of the auto industry gets a **0.05%** improvement. For steel outside the electric route it means **0.02% in the US and 0.01% in China**. A process-specific improvement might have no use at another type of furnace. The two starting assumptions are deliberately different. The scenarios are possible reversals, with no probabilities attached. Keep the years and units separate.

In each row let a and c be the US and Chinese starting gains. Let b and d be the gains elsewhere at full transfer. For d > b, China exceeds the US exactly when w > (a−c)/(d−b). This is [ResearchLab.SpatialCost.coverage_iff](../../proofs/ResearchLab/Economics/SpatialCost.lean). The [vehicle application](../../proofs/Studies/ActiveLines.lean) checks the first threshold. For steel, 58,209 / 4,288,709 gives the second. Varying the two production levels and electric shares over their last printed half units gives 1.28–1.43%. The tests cover all 16 corners. This is rounding uncertainty only. In both examples the larger input to the result is the **unmeasured transfer rate**.

If instead the whole industry gets a uniform improvement within each country, the size of that improvement can differ across countries. The Chinese improvement per unit has to exceed just **33.7%** of the US one for more vehicles, **7.91%** for more crude steel, or **55.7%** if only electric steel qualifies. For example at half the US rate China would add more vehicles and more crude steel under broad coverage, but fewer tonnes under electric-only coverage. If the quantity is fixed by buyers, either side can save money without producing anything extra.

## A trap in the national numbers

The three issuers' Chinese output fell by 631,362 vehicles between the two ten-month windows. [October 2025](https://www.stats.gov.cn/english/PressRelease/202511/t20251117_1961875.html) and [October 2026, indicator table and note 2](https://www.stats.gov.cn/english/PressRelease/202611/t20261117_1965883.html) show 27.325 and 26.412 million nationally. The decline between those publications is 3.34%. China's statistical office reports **4.1%** on a more comparable set of enterprises.

Dividing the three-firm fall by the difference in the printed levels gives 69%. Reconstructing a prior level from the rounded official growth rate gives about 56%. We should avoid crediting either number as the fraction of a national decline explained by these firms. The coverage of the two sources and intercompany substitution are unresolved. A matched same-period US firm lead is compatible with a much larger production base in China.

The steel test found another trap. For [484 steel assets](../production-graph/steelgraph.md#which-evidence-is-independent), reported CO₂ can be reconstructed from modeled activity and emission factors. Counting emissions as a second independent measure would double count evidence. National scaling alone cannot reconcile all the plant and issuer figures. Keep each owner, reporting boundary, process and physical site separate.

## Where the advantage could move

- **Price of running the program.** The [hardware comparison](execution.md) puts far more industrial robots in China and more estimated cumulative AI chip arrivals in the US. Neither measures spare usable compute at a plant. A system that generates a small reusable controller once is economically different from an expensive call on every cycle. A [US office cost exposure](../trade-stop/desk_prices.md) could also be valuable even where the US makes fewer physical goods.
- **Who captures the gain.** [Changing site cost](returns.md) can favor more plants or fewer. The owners of those plants, their customers and the supplier of a required service may be in different countries. [Household purchasing power](incidence.md) and global market share need separate data.
- **What an expert is paid for.** A [robot simulation](../productive-capacity/relearn.md) chose the best controller but the wrong repair twice. The person who discovers the error may enjoy scarcity for one project. If every factory receives the fix, the gain can accrue mostly to the many users. Test a [doctoral program](../productive-capacity/doctoral.md) against equal years of work experience on the next unfamiliar line. Ask whether it teaches discovery of the next error.
- **Political leverage.** A [chip tool supplier](../leverage/controlgame.md) can grow sales while shipping from old stock. In the sequential game a government funds earlier substitution only when qualification is feasible. Cheaper software can also lower the cost of administering controls. The [public record of diffusion](../leverage/spillover.md) separates commentary, trials, production and delivery. A conflict could accelerate learning while giving only weak evidence about next year's effective capacity. We have no basis here for updating the probability of a war.

## The next test

**Production forecast frozen on 27 December 2026.** In January–October 2027 I expect the three groups together to produce more in the US than China. My primary predictor repeats the 2026 ten-month volumes, 2,570,081 US and 1,693,530 Chinese. The rival adds the change since the same 2025 window, giving 2,722,763 and 1,062,168. I favor the first because extending a large drop for one selected group is fragile. Both predict a US lead. The lead alone cannot choose between them.

Use the first set of issuer production releases covering those ten months available by 31 December 2027 UTC. Match the [previous company definitions](automakers.md#replay), sum monthly figures where necessary and exclude sales. Missing comparable data for any firm means no score. Preserve revisions separately. Smaller absolute error in the pooled Chinese share wins. Report the observed rank independently, with a tie counting as a missed lead. No model changes after retrieval. [Predictions and scenario cutoffs](reach-lock.json), SHA-256 `a3cb8b6da2e30b182b40a4586bf7eec8965aec17dfcb726a35698e84f9e9b07f`. This forecast tests persistence of the base. The period is still ahead.

**The more valuable causal test needs different evidence.** Recruit matched plants inside and outside one group before an upgrade is offered. Randomize rollout timing where feasible. For every eligible line follow accepted units per scheduled hour, input consumption, measured computation, refusals, hiring, changes in orders and repeat deliveries at 30, 90 and 365 days. Include nonadopters and lost bids. Compare the realized increments with both sides of the threshold, including the possibility that the initial improvement was zero. Report any output displaced elsewhere. Without that evidence the numerical exercises identify how much transfer would be enough.

## Replay

Run `just verify-reach` for the [calculation](reach.py), [tests](test_reach.py) and frozen calls, then `just verify-reach-data .local` to replay the automaker and steel sources and check the official change in coverage. This synthesis reuses the two studies' data, searches, limitations and validation. The steel sensitivity and coverage audit were chosen after seeing both results. [Dependencies](../../frontier/lineage/reach.json).

[Release reach-v1](../../releases/reach-v1.json) pins this calculation. Run `just replay reach-v1 reach`, `just replay reach-v1 reach-data` and `just replay reach-v1 knowledge` with the pinned environment and inputs.
