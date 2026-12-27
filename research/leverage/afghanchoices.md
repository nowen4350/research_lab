# Do fewer alternatives make danger more acceptable?

**The Afghan evidence leaves that claim open.** A training offer raised the chance of reporting cash earnings by 5.3 percentage points. The same experiment found no clear shift in relative willingness to support the Taliban from training. In a separate study, some participants described a duty to resist occupation. An elder described joblessness. Neither study measured how a credible alternative changed a person's voluntary acceptance of danger.

## Kandahar

[Lyall, Zhou and Imai, pp. 6–9, Figure 2 and Table 1](https://www.jasonlyall.com/wp-content/uploads/2019/12/APSR_LyallZhouImai.pdf#page=6) studied 2,597 selected young people in and near Kandahar City. Mean age was 20.4, 940 were women and 28% were employed at baseline. Agencies and local leaders helped select them. The study has no data on people screened out. Assignments were disclosed after baseline.

The researchers randomized an offer of vocational training versus a waitlist within blocks (1,298 versus 1,299). Courses lasted three or six months. Clerical problems left only 1,168 matched phone records. The team randomized a one-time US$75 transfer again within that subset, conditioning on training assignment. The other 1,429 stayed in the training comparison. Cash assignment was 586 versus 582 overall and **273 versus 270 on the waitlist**. Only 348 of 586 had accessed the account by the first survey.

The first survey ran April 27–May 14, 2016 after the April 22 transfer notification. The second ran November 10–December 5. [Completion](https://www.jasonlyall.com/wp-content/uploads/2019/12/APSR_LyallZhouImai.pdf#page=15) was 1,862 then 1,712, with 1,322 at both and 345 at neither. These are whole-study counts. Assignment showed no clear differential attrition, but students were more likely to drop out. Missing outcomes for 885 people at the second survey could still matter.

The [randomized response index](https://www.jasonlyall.com/wp-content/uploads/2019/12/APSR_LyallZhouImai.pdf#page=12) subtracts mean stated willingness across five government items from the mean across four Taliban items. A private spinner sometimes mandated an answer. Estimates adjust for that randomization. Positive values favor the Taliban **relative to** government. This differs from the paper's separate policy endorsement experiment.

| Assignment contrast | Outcome and survey | Effect in percentage points [95% CI] |
| --- | --- | ---: |
| Training vs waitlist | Earned any cash in prior month, second | +5.3 [0.7, 9.8] |
| Cash vs control, eligible sample | Relative willingness, first | −9.6 [−17.6, −1.6] |
| Cash vs control, waitlisted and eligible | Relative willingness, second | +10.8 [1.4, 20.2] |
| Cash effect under training minus cash effect on waitlist | Relative willingness, second | −16.7 [−29.8, −3.5] |
| Same interaction among men | Stated willingness to enlist in Afghan government forces, second | +38.1 [16, 60.3] |

These are the authors' intention-to-treat estimates ([p. 10](https://www.jasonlyall.com/wp-content/uploads/2019/12/APSR_LyallZhouImai.pdf#page=10), [p. 13 and n. 25](https://www.jasonlyall.com/wp-content/uploads/2019/12/APSR_LyallZhouImai.pdf#page=13)). Training had no detectable marginal index effect at either survey, nor did cash at the second. A null result allows effects of either sign. The early and late cash rows cover different populations. The **+10.8** runs against a simple prediction that relief always lowers relative support. Adding the interaction implies about −5.9 points for cash under training. The two intervals alone cannot give its standard error without covariance.

The male subgroup item comes closest to a choice about danger. It concerns government service, is one of many survey comparisons and records intentions. The interaction cannot be read as the fraction who enlisted. Matching occurred after training assignment, so the two cash comparisons could differ in composition. The authors found little evidence that cash improved livelihoods. Public government involvement could change views of government independently of income. A temporary transfer and a course offer each fall short of a guaranteed safe job.

## Helmand

[Farrell and Giustozzi, p. 846](https://foreignpolicy.com/wp-content/uploads/2015/01/27ba3-89_4_03_farrellgiustozzi.pdf#page=2) report **53 interviews with Taliban commanders and fighters in Helmand** in autumn 2011–spring 2012, plus 49 with members elsewhere and 58 with nonmember elders. Separate field teams and expert transcript review helped cross-check accounts. These were retrospective interviews with accessible people. Missing are a comparable sample of eligible people who declined and an account of those unavailable or dead.

[On pp. 853–54](https://foreignpolicy.com/wp-content/uploads/2015/01/27ba3-89_4_03_farrellgiustozzi.pdf#page=9), most member accounts stressed opposition to foreign occupation. Some described religious obligation or personal loss. The specific example of youths treating membership as work came from **an elder**. One member alleged punishment for refusal, five elders denied local compulsion, and others described social pressure. Selection, hindsight and incentives to justify participation limit attribution. No defensible motive or coercion rate follows from these numbers.

## The agency premise

The [worker agency question](collective.md#who-can-refuse) concerns the value of refusing. Holding danger, compensation, beliefs and penalties fixed, a person with a worse fallback might accept an unchanged risk without becoming more tolerant of risk. A penalty for refusal can also generate participation. Neither establishes who controls a collective decision.

Even the relative survey measure admits opposite stories. From a hypothetical 50% on each index, changes of (+10.8, 0) or (−2, −12.8) points both give +10.8. The Taliban component falls in the second example. These are arithmetic illustrations. No individual transition follows.

A discriminating historical test would need an independently changed, usable alternative known before the decision, comparable danger and terms, and records of voluntary acceptance **and refusal**, including those outside the organization. Separate threatened cases and check whether missing refusals could reverse the conclusion. Neither paper supplies this comparison. No estimate transfers to workers.

## Replay

Exploratory review of two papers, selected for random assignment and direct participant accounts. Four local searches yielded one unrelated news hit and no usable local paper. See the [queries and two PDF locks](afghanchoices-files.json). [Published HTML](https://www.cambridge.org/core/journals/american-political-science-review/article/can-economic-assistance-shape-combatant-support-in-wartime-experimental-evidence-from-afghanistan/CDD1F42DC1506A23A1AF3B9FA20F4A12) verified minus signs that extract as 2 in the author PDF.

```sh
PYTHONPATH=. uv run --locked --offline python research/leverage/afghanchoices.py
uv run --locked --offline python -m pytest -q research/leverage/test_afghanchoices.py
PYTHONPATH=. uv run --locked --offline python research/leverage/afghanchoices.py --root .local
```

The [public check](afghanchoices.py) reconciles [assignment cells, follow-up, contrasts and examples](afghanchoices.json). The last command checks bytes and passages in `.local/afghanchoices/v1/`, matches five published estimates and intervals, and recovers nine counts. Figure cells and interview interpretation require manual review. No participant data or model refit. [Tests](test_afghanchoices.py) · [Dependencies](../../frontier/lineage/afghanchoices.json).

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 afghanchoices`, `just replay race-v1 afghanchoices-data` and `just replay race-v1 knowledge`.
