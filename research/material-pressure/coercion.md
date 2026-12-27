# Does a threatened loss tell us who will concede?

**A lower forecast for an entire group can look like skill at ranking crises.** The model scored better for the 20 threats with China as primary sender to the United States. Among those cases it never once saw the target ranked as facing greater costs. In the other direction only five observations differentiated cases with otherwise similar information. Those the model ranked higher produced fewer direct concessions.

We should retain two questions about [pressure over materials](README.md). Can a government impose a cost? Given a dispute, will pressure induce a change? Our [physical account](../capital-worlds/exit.md) addresses part of the first. This test addresses part of the second. Neither produces a probability of war.

## Frozen comparison

[Protocol](coercion-plan.md) · [Predictions and training counts](coercion-lock.json) · [Scores](coercion.json) · [Sources and library search](bargain-evidence.json)

The question, [forecast code](sanction_inputs.py), source digests and SHA-256 of the exact probabilities and training counts in row order were committed in `60ffa79` before test scoring. The experiment is retrospective. Predictors and outcomes share files, costs come from retrospective coding, and selection into the data is strategic. The split protects against our own later tuning. It cannot recover what was known at the time.

- In the [UNC TIES collection](https://sanctions.web.unc.edu/wp-content/uploads/sites/18834/2021/04/tiesusersmanualv4.pdf) use the [1,412-row workbook](https://sanctions.web.unc.edu/wp-content/uploads/sites/18834/2021/04/TIESv4-1.xls). The [data paper](https://eprints.whiterose.ac.uk/id/eprint/126201/3/TIESupdateRR11.25.2013.pdf#page=10) reports the same count. Exclude 359 without a coded threat. Set aside all 52 involving China, including secondary senders. Train on 325 other threats with start before 1990 and recorded end in 1945–89. Drop 106 others, including later endings. Test 570 starts in 1990–2005.
- In [Zhang and Shanks](https://doi.org/10.1177/07388942241248274), the [project description](https://raw.githubusercontent.com/Trade-War-Lab/China-TIES/7062eec59576d81f8df0a50ff3cafd4709abcfc0/README.md) mentions 135 sender and 88+ target episodes. The pinned [sender file](https://raw.githubusercontent.com/Trade-War-Lab/China-TIES/7062eec59576d81f8df0a50ff3cafd4709abcfc0/CESv1Sender_2025c.csv) contains 127 rows and [target file](https://raw.githubusercontent.com/Trade-War-Lab/China-TIES/7062eec59576d81f8df0a50ff3cafd4709abcfc0/CESv1Target_2025c.csv) 66. Of the 105 sender-side threats only 51 list China as primary. Of the 54 others, 46 carry a Security Council flag. The target file contributes 36 threats. Keep repeated IDs and the recorded coding, including missing data. There is overlap with the global collection. These checks are dependent.
- A direct concession includes partial or complete acquiescence before or after imposition, final codes 1, 2, 6 and 7. A broader measure adds negotiated changes 5 and 10. Other codes in 1–10 count zero. Separately predict whether sanctions are imposed after a threat. See [global outcome codes](https://sanctions.web.unc.edu/wp-content/uploads/sites/18834/2021/04/tiesusersmanualv4.pdf#page=12) and the [China manual](https://raw.githubusercontent.com/Trade-War-Lab/China-TIES/7062eec59576d81f8df0a50ff3cafd4709abcfc0/CESv1%20Codebook%20CMPS%20copy.pdf#page=15). For each endpoint, missing labels remain unknown. A threat without sanctions can succeed.
- Learn the training base, trade issue, US sender and institutional context, then coverage of both expected costs, then whether expected costs rank higher for the target than the sender. Each prefix uses the prior rate with the fixed shrinkage weights in the protocol. The global file additionally splits on [stated commitment](https://sanctions.web.unc.edu/wp-content/uploads/sites/18834/2021/04/tiesusersmanualv4.pdf#page=6). No actual cost enters. [Global costs](https://sanctions.web.unc.edu/wp-content/uploads/sites/18834/2021/04/tiesusersmanualv4.pdf#page=8) and [China costs](https://raw.githubusercontent.com/Trade-War-Lab/China-TIES/7062eec59576d81f8df0a50ff3cafd4709abcfc0/CESv1%20Codebook%20CMPS%20copy.pdf#page=14) use three ordered bins with different wording. Mapping their ranks and treating the column names as counterparts are assumptions.

Each of 763 test threats gets three forecasts at each applicable model level. There are 2,289 endpoint rows. Compare mean squared probability errors on the same known labels. A positive gain means the added variable reduced error. Here and below a gain of 1,000 means **0.001** error units. Bounds assign unknown binary labels either value, retaining the full denominator. Row-wise minima and maxima are attainable under that freedom. These are sensitivity bounds, not sampling intervals.

| Test population | Direct yes / scored / all | Gain over coverage | Full-data range | Gain over context |
|---|---:|---:|---:|---:|
| World | 172 / 401 / 570 | +5,543 | −16,973 to +14,541 | −1,414 |
| Trade | 43 / 166 / 310 | +16,118 | −23,714 to +24,175 | −232 |
| Other issues | 129 / 235 / 260 | −1,926 | −8,935 to +3,054 | −2,249 |
| China primary | 8 / 50 / 51 | +13,122 | +12,865 to +12,865 | +22,716 |
| China target | 3 / 20 / 36 | +4,033 | −28,621 to +16,461 | −15,402 |
| Other primary in China sender file | 7 / 53 / 54 | −28,381 | −28,813 to −27,274 | −106,194 |
| Global China cases | 7 / 33 / 52 | +2,826 | −15,956 to +10,806 | −3,063 |

**Three of five calls passed.** Pressure cleared +1,000 for world concessions and beat coverage in each of the two primary China tests. It failed to improve both world subgroups. Adding stated commitment worsened imposition forecasts by 9,630 against a required improvement of 2,000. Even the simple historical base scored better on imposition than the pressure and commitment variants, 0.2570 versus 0.2760 and 0.2856. The world concession model also lost to simple context. Calling all three successes evidence of leverage would miss these comparisons.

## When a level shift passes the test

The following diagnostic was developed **after scoring**. In each population and cell defined by trade, US sender, institution and cost coverage, average the pressure probabilities using all rows before selecting known outcomes. Give everyone in the cell that same probability. This counterfactual keeps the level of the revised forecast. The comparison measures the value of assigning its higher and lower forecasts individually. It uses the test covariate distribution and cannot be deployed unchanged at the first arrival.

| Direct concessions | Higher target cost, yes / scored / all | Rows whose forecast differs from their cell average | Gain over the cell average, scored | Range with unknowns |
|---|---:|---:|---:|---:|
| World | 25 / 41 / 45 | 453 | +1,689 | −1,174 to +2,796 |
| World trade | 5 / 6 / 6 | 254 | +4,540 | +1,145 to +2,967 |
| China primary | 1 / 3 / 3 | 24 | +937 | +918 to +918 |
| China target | 1 / 5 / 5 | 5 | −8,314 | −4,619 to −4,619 |
| China to US | 0 / 0 / 0 | 0 | 0 | 0 |
| US to China | 0 / 4 / 4 | 5 | −11,877 | −8,314 to −8,314 |

For China to the US, 18 have both scores and two lack coverage. There is **one** direct concession, on a row with missing cost evidence. The +20,388 gain over coverage comes entirely from changing levels. For US to China, 2 of 14 scored threats produced concessions. The one varying cell has **one success among three lower-ranked and zero among two higher-ranked**. All six unknown responses are in cells with identical forecasts, so they cannot reverse this assignment loss. The sample is tiny and these are the recorded actors. No inference of hidden direction by an unnamed coalition member.

For lower and higher forecast groups of size l and h, positive counts a and b, common gap d = high minus low, the reduction in **total** squared error from assigning the two forecasts is

```text
d [2 (l b − h a) − d l h] / (l + h).
```

[Sorting](../../proofs/ResearchLab/Economics/Sorting.lean) proves this identity, the worst assignment of missing responses and the effect of shrinking the spread. The common level cancels. [ThreatRanking](../../proofs/Studies/ThreatRanking.lean) shows in `adverse` that **every strictly increasing pair** loses to its own average in the varying bilateral cell. This says nothing about episodes or attributes the cell never varied on.

## How much evidence is doing the work?

In the world trade sample six cases have higher expected costs for the target. Four matched cells vary, and 56 observations sit in cells with no split. [The reader](../../proofs/CheckBargain.lean) checks their counts and forecast gaps against the [results](coercion.json). With 144 missing outcomes, `trade_range` and `partial_gain` prove a positive assignment gain under any completion and any common positive fraction of the fitted spreads up to one. The upper and lower bounds in the proof are rounded outwards.

- Remove each of 30 sender codes or 55 target codes in turn, recompute the pooled reference and complete unknown outcomes adversarially. The smallest gains are +403 and +483. Removing any one of the six higher-cost threats leaves at least +503. **Recoding** one of the five higher-cost concessions as refusal makes the lower bound negative in two of the five trials. The worst is −482. None of those edits says the original coding is wrong. Countries and repeated disputes may share causes.
- Remove every ID repeated anywhere in its file. China as primary retains 42 scored of 43, with +10,544 over coverage. China as target retains 19 of 34 with +1,060. The bilateral assignment signs are unchanged. Use negotiated outcomes as well and the China-target coverage gain switches from +4,033 to −17,768.
- Restrict to China-target records with the TIES flag off. Only three of eight have known outcomes and assignment gain is zero. Removing the US sender alone from the target sample leaves six known outcomes and zero variation within cells.
- Globally, 124 of 242 known outcomes without imposition show direct concessions. With imposition, 48 of 159 do. Another 45 and 124 are unscored. Seven world stage codes disagree with the imposition field. Removing them leaves +4,775 over coverage. The pressure model improves over coverage in imposed cases and worsens in the others. The composition change could arise even if implementation has no causal effect. See the [TIES selection discussion](https://eprints.whiterose.ac.uk/id/eprint/126201/3/TIESupdateRR11.25.2013.pdf#page=4), [Drezner](https://users.ssc.wisc.edu/~mchinn/drezner_IR2011.pdf#page=5) and the [economic coercion review](https://elenamclean.weebly.com/uploads/3/8/0/1/38017063/oho_2021.pdf#page=9).

## Use in the lab

Carry both a country-level base-rate change and a within-context comparison into [the order game](shifting.md). The data provide no numerical prior for the game's contest, acceptance or leadership payoffs. A useful replacement test would timestamp a public demand, credible reciprocal offer, available stock and alternative delivery date **before** a response, including abandoned and negotiated cases. Resolve eligibility and outcomes independently. The [chip chronology](license_demand.md) shows why a licence alone cannot score a concession.

## Checks

`just verify-bargain` checks published aggregate arithmetic. `just verify-bargain-data .local` recomputes predictions before scoring, checks all source hashes and selected passages, then rebuilds the comparisons. [Scorer](coercion.py) · [tests](test_coercion.py) · [lineage](../../frontier/lineage/bargain.json)

[Release bargain-v1](../../releases/bargain-v1.json) pins the three comparisons, 27 saved inputs and the forecasts locked before scoring. With the [restored archive](../../releases/), run `just replay bargain-v1 bargain`, `just replay bargain-v1 bargain-data`, `just replay bargain-v1 knowledge` and `just replay bargain-v1 cached-bargain proofs/.lake/packages`.
