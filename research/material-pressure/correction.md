# A country-code collision changes a reserve decision

**Use this revision for the mine and reserve numbers.** At the 10% budget, adding a conflict flag used to cost 11 covered drops. The corrected estimate is six. At 20%, a one-drop loss turns into a two-thirds gain. Both signs remain possible there given missing outcomes. Counting fractions is appropriate here because the allocation divides capacity equally across tied scores.

[Before-score plan](repair-plan.md) · [Code correction](repair.py) · [Two-set check](recheck.py) · [Changed tables](prior.json) · [Conflict forecast in the other direction](risk.md) · [Checks](README.md#checks)

## Which records changed?

The [original British Geological Survey series](../continuity/files.json) store country name and two ISO codes. In the archived 1989–2024 snapshot, every production row with the exact combination Congo, CG, COD has the three-letter code of a different country. The [UN table](https://unstats.un.org/unsd/methodology/m49/overview/) pairs CG with COG for the Republic of the Congo and CD with COD for the Democratic Republic. In 2024 the earlier copper routine saw two mine quantities under COD, 7,560 and 3,157,579 tonnes, and discarded both as ambiguous. This affected the global denominator as well as the countries.

Check all 262,180 records. Of 91,798 production entries, 89,869 already match and 1,810 are outside the current two-letter crosswalk. Preserve the latter. Correct 119 in a temporary copy, leaving source files intact. No other disagreement is accepted. Oil and gas account for 56, gold for 18 and copper for ten, split evenly between stages. See the [counts by product](repair-predictions.json). Ambiguity unrelated to these two countries can remain. The corrected metal panel still excludes 20 ambiguous records.

The [knowledge graph](../../frontier/knowledge.md) for the 2020 and 2024 inputs led to ten dependents each before revision. We saved the graph and traced both the upstream panel and the two downstream forecasts. The correction preserves the exact previous [continuity](../../releases/continuity-v1.json) and [allocation](../../releases/allocation-v1.json) releases. The old checks still require 4,530 observed outcomes. The corrected allocation requires 4,574. The revised code reproduces the original three result files before generating any changes. The [delta](prior.json) contains the changed aggregate fields and a digest of each full set.

## A small gain that does not travel

The [original forecasts](../continuity/warnings.md#can-prior-conflict-predict-lost-production) split on a prior 20% output fall, then add the previous year's internal-conflict flag. Rates use data through 2014. Apply those same fitted metal rates to 2015–24 quantities in all three panels. Positive gain means the additional split lowered squared error.

| Test panel | Known | Missing | Gain | Range over every missing label assignment |
|---|---:|---:|---:|---:|
| 14 metals | 4,574 | 23 | +0.00004935 | +0.00002405 to +0.00007378 |
| 2 fuels | 1,867 | 3 | −0.00007958 | −0.00008278 to −0.00007604 |
| 4 ores | 1,197 | 11 | +0.00027716 | +0.00024209 to +0.00031848 |

The primary metal loss falls from 0.13774265 to 0.13769330. All 117 single-country omissions with fixed fits retain the sign. Equal weighting of countries raises the gain to 0.00010117. Yet 2,055 of 10,000 whole-country resamples have nonpositive gains and the central order-statistic range is −0.00005971 to +0.00016433. The corresponding counts are 8,922 for fuels and 227 for ores. Giving the model's rate the weight of five past observations and updating with local history reverses the metal gain to −0.00000334. Using future conflict still gives +0.00002665. Causality and transfer remain unresolved.

[AdjustedWarnings](../../proofs/Studies/AdjustedWarnings.lean) reuses the [exact missing-label analysis](../../proofs/ResearchLab/Economics/WarningTest.lean). `observed`, `missing_metals`, `missing_fuels` and `missing_ores` check the signs in the table with the frozen four-cell probabilities. The [reader](../../proofs/CheckPressure.lean) binds twelve counts per table, ordered by earlier decline then conflict, negatives then positives then missing. This quantifies over labels on fixed eligible rows. Misclassification of eligible countries or changes to the training years are outside that guarantee.

## What moved at a fixed rule?

The [partial pooling model](../continuity/pooled-reserve.md) estimates a prior rate from other countries in the same product and previous-drop group. It updates with each country's earlier experience. The central comparison uses prior weight ten. It then buys fractional cover on the highest probabilities under a yearly budget rounded down. There are now 4,597 decisions, 765 known drops and 1,152 rows with fewer than five local training observations. Sparse squared error is 0.22939 for local estimates and 0.17994 with partial pooling.

| Yearly share | Budget over ten years | Covered drops without flag | With flag | Change allowing all missing outcomes | Coverage moved by splitting |
|---|---:|---:|---:|---:|---:|
| 5% | 224 | 78 | 69 | −10 to −8 | 50 |
| 10% | 454 | 136 | 130 | −10 to −4 | 87 |
| 20% | 915 | 244⅓ | 245 | −⅓ to +2⅔ | 102 |

Local estimates cover 117.24 at 10%. At the same budget the flag costs between 10 and 11 at prior weight two but the range at forty is −2.5 to +0.5. These are changes in normalized coverage of series, with no weighting by tonnage or harm.

A different question is how the **recoding itself** altered the assignments. At 10%, 43 series-years enter eligibility and one exits. Without the flag, nine allocations change, three units leave their original assignments and five enter others. With the flag, twelve allocations change, four units leave and six enter. The two-unit difference is the increase in budget from the larger eligible set. These comparisons retain commodity, units and year in the identity.

## Consequences for other claims

- [Participation and continuity](../continuity/conflict.md) use unchanged UCDP records. The illustrative service-days proof depends on specified overlap and timing. Its arithmetic stays intact. Keep the revised weakness of national predictions as motivation only.
- The [roster question](../../frontier/questions.md#worlds-roster) still needs independent service outcomes. Updating metals cannot resolve it.
- The [copper prediction](risk.md) changes 3,351 of 73,314 forecast probabilities. Its four judgments survive. It asks the reverse question and shares observations with this test.
- A revised country reference, a new BGS vintage or a conflict definition change requires a fresh comparison. Keep both current sets fixed.
