# Can electoral exposure predict China's next tariffs?

**It failed this test.** The [previous study](tariff-choice.md#what-would-distinguish-the-stories) asked whether US political geography could distinguish products China chose from alternatives it left out. In the 2019 manufacturing sample, trade alone ranked the announced product higher 50.98% of the time. Adding the electoral measures gave 50.97%. A coin flip scores 50%.

The strongest clue came after scoring. Related products were treated alike more often than their sector and past tariffs would suggest. Even a model that freely rewards whole groups still faces **106 disjoint contradictions** if swaps within a group were feasible. Investigate which products really were interchangeable before estimating more political weights.

## The frozen test

[Kim and Margalit](https://www.cambridge.org/core/journals/international-organization/article/abs/tariffs-as-electoral-weapons-the-political-geography-of-the-uschina-trade-war/2E5E7846A558CFA69CE9648EC18FE581) report evidence of political targeting. We could read the abstract and could not obtain the [replication files](https://doi.org/10.7910/DVN/1GGBBK) via the archive API. We test a narrower implication independently. A model trained on Chinese choices in 2018 should rank 2019 targets better if we include the fraction of manufacturing establishments in competitive Republican House districts. A different year, measure or sector could yield a different answer.

The [protocol](tariff-protocol.md) and [prediction digest](target-prediction.json) were committed in that order before decoding the two 2019 annexes. This is retrospective. Dates, official totals and what happened to each tranche were public and known. We used later data releases for earlier years. Nothing in this test estimates whether Washington intended to provoke a response.

Within a two-digit product chapter and the same **listed or unlisted in 2018** status, compare each newly announced product group to each group absent from the new round. Hold the observed number of slots fixed in each comparison group. Give ties half credit, average pairs within chapters and give each informative chapter one vote. Only the first row is primary.

| Choice in 2019 | Products in comparisons | Pairs | Chapters | Trade | With politics |
|---|---:|---:|---:|---:|---:|
| Named in August versus omitted | 3,398 | 63,866 | 71 | 50.98% | 50.97% |
| Took effect in September versus all others | 2,881 | 18,389 | 56 | 50.73% | 49.88% |
| September versus December-only among those named | 1,607 | 10,076 | 51 | 51.51% | 50.51% |

The primary gain was **−0.011 percentage points**. In 5,000 chapter resamples the middle 95% ran from −0.82 to +0.71 points. Omitting one chapter at a time gave −0.15 to +0.23. Politics helped in 22 chapters, tied in 29 and hurt in 20. It missed the preset one-point gain with a positive lower endpoint. These are sensitivity checks on one joint policy decision. Many pairs share a product or industry.

- Adding party and competitiveness separately gave 51.39%. Adding their joint share cost 0.42 points. Allocating establishments equally across districts in split counties gave 51.03%.
- Just counting other countries supplying China scored 52.89%. Bilateral value scored 48.48%. Neither measures technical interchangeability. Pooling all pairs gave 47.29% for trade and 47.64% with politics. Removing the match on prior listing gave 48.49% and 48.33% with equal chapter weights. See [all six comparisons](target-results.json).
- The [inverse calculation](tariff_choice.py) holds the economic score fixed and lets a policymaker add any nonnegative bonus per unit of close-Republican exposure. In 19,389 pairs the selected product scored strictly lower economically and no higher politically. Only 14 of 91 informative chapter-history groups admit even their own bonus making every selection weakly optimal. Searching all 25,782 positive crossings for **one common bonus** with the answers in hand raises the best score to 53.97%. That ceiling only applies to this additive family. The fitted political model instead re-estimates all coefficients on 2018.

## What took effect

The US [May proposal](https://ustr.gov/sites/default/files/enforcement/301Investigations/84_FR_22564.pdf) and [August 20 revision](https://ustr.gov/sites/default/files/enforcement/301Investigations/Notice_of_Modification_(List_4A_and_List_4B).pdf) preceded [China's August 23 announcement](https://gss.mof.gov.cn/gzdt/zhengcefabu/201908/t20190823_3372928.htm). We recovered 1,622 proposed six-digit codes. Of these, 1,604 recur on the revised US lists, 1,443 early and 334 late with 173 shared. This projection cannot detect removing only part of a group. Beijing could observe the schedules, choose other goods and split its own response by date. Neither government's private offers are observed.

China's 1,717 September and 3,361 December national lines collapse to 3,311 distinct six-digit groups, 120 spanning both. The ministry [confirmed the first tranche](https://gss.mof.gov.cn/gzdt/zhengcejiedu/202002/t20200206_3466536.htm) and [deferred the second](https://gss.mof.gov.cn/gzdt/zhengcefabu/201912/t20191215_3441954.htm). In our menu 2,314 groups were named. At least one increase took effect as scheduled for 683, including 99 spanning both dates. The other 1,631 appeared only in the deferred tranche. This records the schedule. Exemptions and duties collected on particular shipments remain unknown.

Among named groups also appearing exclusively in the early US tranche, 147 of 516 (28.5%) had a September Chinese increase. For late-only US groups it was 15 of 73 (20.5%). The lists cover opposite directions of trade. National sublines may differ. This descriptive comparison gives no causal estimate of reciprocal punishment. Of 3,378 previously listed products in the menu 2,030 were named, against 284 of 458 previously absent.

## What moved together

**Exploratory, after the frozen result.** Define a family by the first four tariff digits. Of 735 families with several products in the sample, 283 contained both selections and omissions. A rule forcing all members of each family to receive the same decision makes at least **473 errors**, even choosing the majority outcome after the fact.

For a more flexible comparison, pair products within families and shuffle the 2019 decisions inside their larger two-digit chapters, preserving the number selected in each history group. Exclude groups with no within-family pairs or no variation in decisions. The exact random agreement probability within a group of n products with k selected is 1 − 2k(n−k)/(n(n−1)). Weight by sibling pair counts. This statistic asks whether two products got the same answer, including two omissions. It cannot be compared to predictive accuracy in the first table.

| Prior history required to match | Pairs with same decision | Observed | Expected from shuffle |
|---|---:|---:|---:|
| Any 2018 listing | 7,040 / 8,802 | 79.98% | 66.86% |
| Same count of national sublines in each of six 2018 annexes | 2,447 / 2,863 | 85.47% | 66.14% |

The second comparison has 154 informative groups across 60 chapters. In 1,999 shuffles (seed 301) the middle 95% gave 1,841–1,952 agreements. None reached 2,447. Omitting any one chapter left an excess of 16.65–20.79 points. Family members can share technical requirements, legal drafting, suppliers and political exposure. Clustering alone cannot identify a bargaining strategy.

## Which swaps contradict the model

Suppose Beijing values each chosen product's frozen trade score plus a nonnegative reward for its share of establishments in close Republican districts. Let that reward vary by group. Add **any function of the complete vector of group counts**, including arbitrary complementarities between groups. A group here is a four-digit family crossed with 2018 tariff history. Swapping members within the group preserves the entire vector.

If an omitted member has a strictly higher trade score and at least as much political exposure, this model would prefer it whenever the exchange is feasible. The [Lean application](../../proofs/Studies/TariffSwaps.lean) proves this comparison in `Studies.TariffSwaps.swap`. `Studies.TariffSwaps.exceptions` applies the [matching bound](../../proofs/ResearchLab/Economics/MatchCover.lean) to count minimum exceptions. The executable uses the frozen scores and exposure fractions to billionths, with one unit per product. The proof takes scores, identities, feasible swaps, optimality on unmarked pairs and a valid matching as hypotheses.

| Match within a family | Opposite decisions | Strict contradictions | Affected families | Disjoint pairs |
|---|---:|---:|---:|---:|
| Same binary listing history | 1,762 | 748 | 177 | 249 |
| Same six annex counts | 416 | 186 | 90 | 106 |

The [scorer](tariff_score.py) finds 106 pairs sharing no product in the detailed comparison. Thus 106 individual products must be marked to touch every such violation. It also finds 106 marks that do so and checks both certificates. This is the exact number to cover these edges. Removing them need not make the whole choice optimal. Lean checks the implication and Python checks the data. One missing restriction could account for many products. The result implies neither 106 policy mistakes nor 106 independent hidden motives.

## Inputs and limits

[2017 BACI](https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37) has 4,715 US-to-China groups with positive value. The [Census export concordance](https://www.census.gov/foreign-trade/reference/codes/concordance/index.html) yields one manufacturing code for 3,862. Coverage floors in [2016 County Business Patterns](https://www.census.gov/data/datasets/2016/econ/cbp/2016-cbp.html) leave 3,836 across 282 industries. We use counts of establishments, with no imputation of suppressed employment. These are industry proxies for where products might be made. They do not identify exporters. Raw crops such as soybeans are outside the menu. Literal NAICS and HS codes may change scope across vintages.

Of 3,141 mapped counties, 2,677 belong to a single district. We omit 147 establishments with unmatched geography. Of 435 [2016 House races](https://www.fec.gov/introduction-campaign-finance/election-results-and-voting-information/federal-elections-2016/), 47 meet the 55% rule, 28 Republican. Two unopposed winners lack percentages. PA-07 uses 225,678 of 379,649 votes to recover its missing share. Freezing 2016 avoids political changes during the dispute and misses later electoral information.

The [extractor](tariff_inputs.py) and [ranking model](tariff_rank.py) fit 45,076 within-chapter comparisons in 74 chapters in 2018. Alternative suppliers measure existing trade, without capacity or qualification. BACI is a retrospective harmonization including estimated weights. We flag incomplete quantities and use value shares in those cases. [The input ledger](target-inputs.json) records search gaps, official notices, annexes, table fields, page ranges and checksums.

## Could importers have warned Beijing in time?

**An exploratory timing check.** One explanation for an otherwise puzzling omission is that an importer privately documented a costly dependence. China explicitly invited companies and associations to explain the difficulty of finding substitutes. Under the [May rules, pages 1–2](https://gss.mof.gov.cn/gzdt/zhengcefabu/201905/P020190513722406861547.pdf#page=1), separate applications were required for individual eight-digit tariff lines. The filing calendar restricts what the authorities could have learned through this particular channel before the August 23 announcement.

- Applications covering the July and revised August 2018 lists were accepted June 3–July 5, 2019. Give the explanation every possible early product. Remove an entire six-digit group if any of its lines appeared on either list, even if suspended, ineligible or never submitted.
- For the four September 2018 annexes, the [second application portal](https://gss.mof.gov.cn/gzdt/zhengcefabu/201908/t20190828_3375611.htm) opened for drafting on August 28 and accepted submissions from September 2. Both dates were after the announcement. Later applications could still affect exemptions.

| Prior coverage in the sample | Products | Contradictions | Disjoint pairs |
|---|---:|---:|---:|
| Any possible first-window subline | 180 | 4 | 1 |
| Later annexes only | 3,198 | 168 | 98 |
| Neither | 458 | 14 | 7 |

The detailed swap comparison holds all six annex counts fixed, so a pair cannot straddle these rows. Removing the first group leaves **105 disjoint contradictions**. This bounds the reach of an explanation requiring a formal filing on the product itself before the announcement. The small early pool matters. We have no measure of how persuasive an actual application was. Information about related products, expected requests, informal contact and common industry constraints could cross the boundary.

The [calendar check](tariff_calendar.py) reuses the original digest, verifies 12 passages in two additional [records](target-calendar.json) and checks that the three sets of exchanges reconstruct the original counts. This check was designed after seeing the 2019 decisions.

## Next observation

A sharper test would use dated plant specifications, pre-announcement evidence of import dependence and verified alternative suppliers. Separate unavoidable imports from products with feasible suppliers. Freeze the family selection model and the exceptions model separately before another decision. Test whether independently documented constraints explain the within-family reversals better than adding political exposure, with eligibility dated before the choice. Applications filed later can test a mechanism but would leak information into a forecast. This test leaves open a game in which politics chooses sectors and importers shape the exceptions.

## Replay

Run `just verify-tariff-test` for the saved aggregates and [nine tests](test_tariff_rank.py), including 729 bonus comparisons and all 512 three-by-three violation graphs. Run `just verify-tariff-test-data .local` with the 23 ledger inputs under `.local/tariff-test/v1/`. This rebuilds predictions and verifies their digest before decoding either outcome. It uses the offline pinned NumPy package. Run `just verify-proofs` for Lean and the [axiom checks](../../proofs/CheckTariffSwaps.lean).

The [frozen release](../../releases/tariff-test-v1.json) pins the tested revision. Run `just replay tariff-test-v1 tariff-test`, `just replay tariff-test-v1 tariff-test-data` and `just replay tariff-test-v1 knowledge` with the archived inputs and package cache.

For the later calendar check run `just verify-tariff-calendar` for the [two tests](test_tariff_calendar.py), then `just verify-tariff-calendar-data .local` with the same 23 inputs plus two documents in `.local/tariff-calendar/v1/`. The [calendar release](../../releases/tariff-calendar-v1.json) keeps this extension separate. Run `just replay tariff-calendar-v1 tariff-calendar` and `just replay tariff-calendar-v1 tariff-calendar-data` to repeat it from the archive.
