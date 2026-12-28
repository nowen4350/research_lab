# What can a tariff decision reveal about a government's goals?

**Changing the alternatives can eliminate an apparent explanation.** Start with a published model of US–China tariffs. Its estimates of the historical increases imply a US loss even if China never replies. A government willing to absorb a domestic loss to impose a larger foreign loss could choose those increases over doing nothing. Give that government credible access to the paper's calculated equilibrium as well, and this explanation fails in all seven matched cases.

That last condition is the one to investigate. The US controls its own schedule. It cannot unilaterally choose the Chinese response. The paper's equilibrium is a pair of schedules.

[Data](tariff-results.json) · [Code](tariff_choice.py) · [Tests](test_tariff_choice.py) · [Evidence](tariff-inputs.json) · [Dependencies](../../frontier/lineage/tariff-choice.json) · [Replay](#replay)

## Work backward from one finding

We took [Pujolas and Rossbach, *Trade Wars with Trade Deficits*, December 2024 preprint, §7](https://arxiv.org/abs/2411.15092v2). The authors compute welfare changes under different tariffs. We use their calculations as inputs to a new decision problem. We did not rerun their underlying trade model or observe governments' internal payoffs.

The baseline is the paper's 2014 economy. For the historical comparison the authors apply only tariff increases through 2019, leaving other sectors unchanged. This is a retrospective simplification of many choices. In the full model with services, intermediate inputs and imbalances, welfare changes in percent are

| Contingent outcome | United States | China |
|---|---:|---:|
| Both stay at baseline, by definition | 0 | 0 |
| US increases only | −0.003% | −0.009% |
| Both countries' increases | −0.004% | −0.008% |
| Both use their calculated Nash schedules | +0.008% | −0.138% |

See [Table 6, PDF p. 35](https://arxiv.org/pdf/2411.15092v2#page=35) and [Table 2, p. 30](https://arxiv.org/pdf/2411.15092v2#page=30). The last row changes **both** tariff schedules. It cannot be read as a guaranteed payoff to a unilateral US deviation. We exclude the paper's separate free-trade baseline.

## What uncertainty can explain

Use one unit for 0.001% of the relevant country's welfare. The US chooses whether to increase tariffs, assuming no increase by either side if it declines. China observes the move, may attempt a response and may fail to implement it. Failure leaves the US-only outcome. Let p be the chance of an implemented response conditional on the US move. [Our decision model](world_kernel.md) keeps intent, execution and consequences separate. A 50% attempt rate with certain execution looks identical here to certain attempts with 50% execution.

The expected US welfare change is **−3 − p**. No belief about p alone gets it to zero. If national welfare is all that counts and the old policy remains available, the choice requires a further benefit of at least **3 + p** units, or an equivalent change in estimated opportunity cost. The same sign test survives all seven matched specifications and half a unit of rounding per entry. A costly outside option, different forecasts, domestic transfers valued differently by policymakers, or a later concession could all close the gap. No one motive follows.

### A strategic reply

For illustration, suppose the US maximizes its own percentage gain minus w times China's percentage gain, with w nonnegative. This compares changes relative to different national bases. The two units do not represent equal sums of money.

The US prefers the increase or ties precisely when **w ≥ (3 + p)/(9 − p)** against the old policy. At the printed values the threshold rises from 1/3 without a reply to 1/2 with a certain reply. Put w at 0.4. The increase wins if p is below 3/7 and loses above it.

Now let China choose. It values only its own welfare and pays a separate decision cost k if it attempts a reply. Let s be execution success conditional on attempting. The reply recovers one Chinese unit at the printed values. It attempts exactly when s exceeds k, in these units, passing on ties. The US knows this rule and acts on its own ties. With certain execution, k = 0 deters the US in this example. At k = 1, China would pass and the US acts. Observing no response can therefore mean the threat worked or that carrying it out was unattractive. Check whether the initial action happened.

**There is a precision limit.** With independent closed rounding bounds of ±0.5 unit, the highest no-reply threshold and lowest full-reply threshold both equal 7/17. No fixed weight guarantees a strict reversal over every admissible rounding. The Chinese gain from responding could also be zero at a boundary. Neither 0.4 nor either cost was estimated.

## Which alternative was available?

Against both baseline and the equilibrium pair, the historical joint outcome in the full model loses to the latter by **12 + 130w** units. Increasing the weight on Chinese losses makes this particular puzzle harder. A policy-specific benefit of at least that much would be needed if both alternatives were attainable and no other payoffs differed.

We matched [Table 5, p. 34](https://arxiv.org/pdf/2411.15092v2#page=34) to Table 6 by the presence of input-output linkages and services. We matched [Table 4, p. 33](https://arxiv.org/pdf/2411.15092v2#page=33) to [Table 7, p. 37](https://arxiv.org/pdf/2411.15092v2#page=37) by bilateral and aggregate imbalances. Four plus four rows share the full case, leaving seven specifications of one model. These are sensitivity exercises, not independent experiments.

A quick check works on all seven. Take one tenth of each equilibrium welfare change, mixing it algebraically with the zero baseline. Even after rounding the result has a higher US value and a lower Chinese value than the historical joint outcome. Thus its score exceeds the historical score at every nonnegative weight. At least one of the two original alternatives must score higher. No randomization by the governments is required.

The comparison uses the full reply. Change that single fact in the case with aggregate imbalances but no bilateral imbalance. Without a reply the US-only pair (−4, −6) can beat both baseline and the equilibrium pair (−53, −70) with weights from 2/3 through 49/64. A full reply gives (−9, +1). At printed precision the fitting interval disappears for p above 38/721, about 5.3%. This sensitivity describes a counterfactual economy.

### What Lean verified

[Two shared results](../../proofs/ResearchLab/Economics/InverseChoice.lean) prove that a losing comparison to a weighted average implies a better original alternative (`better_alternative`), and that coordinate bounds suffice for every nonnegative relative weight (`two_axes`). [Two applications](../../proofs/Studies/TariffChoice.lean) establish the negative mixture result (`reply_mix`) and a sufficient rounding test (`printed`). For reported historical pair (u,c) and equilibrium pair (s,r) in the units above, the script checks 20u + 11 < 2s and 2r + 11 ≤ 20c. The 11 allows half a unit of error on both sides after scaling. The proofs are conditional on the inputs and available alternatives. They do not certify that either government could achieve the equilibrium from the historical sequence.

## What would distinguish the stories?

The July 5, 2018 [Chinese announcement](https://english.www.gov.cn/state_council/ministries/2018/07/05/content_281476210069328.htm) made a response on 545 items conditional on US implementation. The September 18 [USTR statement](https://ustr.gov/about-us/policy-offices/press-office/press-releases/2018/september/ustr-finalizes-tariffs-200) records public consultation and full or partial removal of 297 tariff lines. They concern different stages. These records support checking timing and eligibility before assuming a simultaneous choice from every possible tariff vector. Public announcements cannot identify private beliefs.

[Kim and Margalit, 2021](https://www.cambridge.org/core/journals/international-organization/article/abs/tariffs-as-electoral-weapons-the-political-geography-of-the-uschina-trade-war/2E5E7846A558CFA69CE9648EC18FE581) report a link between Chinese targeting and the US electoral geography of production. We checked their published abstract. That is a different observation from the aggregate welfare changes. It speaks to which US goods China targeted. It does not estimate Washington's w.

The best next test is a dated choice among actual alternatives. Recover the proposed and revised US lists and contemporaneous Chinese announcements. Before scoring a later round, lock the eligible products, Chinese substitution costs, US exposure and an electoral measure calculated using pre-decision data. Compare a model using economic exposure alone against one adding exposure in competitive districts. Score **which eligible lines China targeted**, and separately which duties took effect. If political exposure adds no predictive accuracy within similar sectors and costs, that would weaken this proposed mechanism. A forecast of US motives needs a separate outcome. The [earlier tariff study](../leverage/truces.md) explains the distinction between announcing and implementing a change.

## Replay

The [frozen study](../../releases/tariff-choice-v1.json) pins the paper version, source digests and checks. Run `just replay tariff-choice-v1 tariff-choice` or `just replay tariff-choice-v1 tariff-choice-data` with the archive.

Run `just verify-tariff-choice` on the saved rows and `just verify-tariff-choice-data .local` with four files under `.local/target-game/v1/`. Run `just verify-proofs` for the four [Lean checks](../../proofs/CheckTariffChoice.lean). The [source ledger](tariff-inputs.json) records the local searches and PDF pages. The [tests](test_tariff_choice.py) compare inverse intervals to direct scoring, check every rounding corner and vary attempt and execution rates separately.

This was a one-paper exploratory reconstruction selected after reading the finding. The success criterion was to isolate which conclusions survive changes in beliefs, the comparison set, reporting precision and the paper's own model variants. No held-out prediction or historical motive was scored.
