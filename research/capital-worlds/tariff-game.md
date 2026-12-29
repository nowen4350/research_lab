# Can identical tariff predictions support different US choices?

**Yes, but the game loses the prediction test.** On 3,836 manufactured product groups, the strategic model scored 1.03654 nats per product on sectors excluded from fitting. A statistical model with the same product features and shared family preference scored **1.02727**. Lower is better. The strategic model lost after deleting any one test chapter.

There is a sharper difference when Washington changes course. Two versions of Beijing's incentives give exactly the same Chinese probabilities at every observed US move. Yet in **133 of 274 product and priority combinations** one version permits delay to be optimal for some US benefit and the other rules it out. Just **22** such disagreements survive independent payoff errors of ±0.001. The result depends on what Washington could change.

[Design](tariff-game-protocol.md) · [Equations and choices](tariff-game-design.md) · [Scores](bargaining-results.json) · [Conditional selections](tariff-game-allocation.md) · [Linked decisions](tariff-game-menus.md) · [Exclusion evidence](tariff-game-evidence.md) · [Additional results](bargaining-challenge.json) · [Dependencies](../../frontier/lineage/tariff-game.json) · [Replay](#replay)

## The observed decision

The US [May proposal](https://ustr.gov/sites/default/files/enforcement/301Investigations/84_FR_22564.pdf) and [August revision](https://ustr.gov/sites/default/files/enforcement/301Investigations/Notice_of_Modification_(List_4A_and_List_4B).pdf#page=2) covered **US imports from China**. Beijing's [August 23, 2019 decision](https://gss.mof.gov.cn/gzdt/zhengcefabu/201908/t20190823_3372928.htm) concerned **Chinese imports from the US**. We model a negotiation over products sharing a six-digit customs code. The goods in those two flows may differ. The model has no national bargaining budget, macroeconomic accounts or deal covering other products.

Reuse the [earlier menu and exclusions](tariff-test.md#inputs-and-limits). Of 4,715 positive US export groups in 2017, 3,862 map to a unique manufacturing industry. Establishment and county coverage leave 3,836 across 282 industries, 93 two-digit chapters and 1,011 four-digit families. China's two annexes give 1,522 omissions, 683 September groups and 1,631 December-only groups. Count the 99 groups spanning both dates as September. The first tranche [took effect](https://gss.mof.gov.cn/gzdt/zhengcejiedu/202002/t20200206_3466536.htm) and the second was [deferred](https://gss.mof.gov.cn/gzdt/zhengcefabu/201912/t20191215_3441954.htm). A scheduled increase gives no measure of duties collected.

## Who can react

1. Washington knows the public features and the priority Beijing gives the family. It chooses additional pressure 0, ½ or 1. Zero leaves earlier measures in place. For predicting the Chinese response, the revised US lists give 2,666 groups at zero, 137 delayed, 899 early and 134 shared, the last coded ¾. Only the 137 delayed May proposals enter the US decision test.
2. A Chinese buyer learns its substitution cost and a private cost of seeking verification. Only the high type can obtain a certificate in the main model. The buyer weighs the chance of lowering its tariff burden against that expense. Beijing observes a certificate or silence, updates its belief and chooses omission, September or December with a logit response.
3. Washington learns the cost of backing down and concedes when this costs less than the avoidable damage. Earlier retaliation imposes more immediate exposure. Later retaliation can be unwound more fully. Washington anticipates the entire continuation when it chooses pressure.

The [solver](tariff_game_model.py) evaluates each family priority separately. The analyst cannot see priority. The [fit](tariff_game_fit.py) averages the two joint family likelihoods, with common shifts −1.4 and +1.4 on the two listed options. At prediction time each gets half weight, without observing sibling decisions. All private costs, response scales and prior formulas are assumptions. Fit at the public prior, then enable reporting with no retuning. The [design note](tariff-game-design.md#exact-response-game) gives the equations, units and uniqueness check.

## Which model transfers

This is exploratory. We knew the earlier results and some specific outcomes. We committed the [protocol](tariff-game-protocol.md) at `eefd07b`, then the scoring details and [composition checks](tariff-game-composition.md), then the [digest](bargaining-prediction.json) at `41ab361` before computing performance. Predictions hold out chapter number modulo five. Industry exclusion additionally removes all training products sharing a test industry. The full refit uses every outcome. Even these held sectors belong to one known policy decision.

| Model | Refit loss | Held sectors | Also exclude industry | Held-sector Brier |
|---|---:|---:|---:|---:|
| Intercepts | 1.03766 | 1.05567 | 1.06730 | 0.64020 |
| Six annex counts | 1.01221 | 1.04821 | 1.06918 | 0.63933 |
| Add older trade and electoral variables | 0.95878 | 1.04700 | 1.11328 | 0.64025 |
| Add 2018 changes and both game proxies | 0.95142 | 1.04433 | 1.11412 | 0.63772 |
| Add family priority, primary control | 0.95920 | **1.02727** | 1.08333 | **0.62608** |
| Family and US schedule | 0.95679 | 1.03164 | 1.10684 | 0.62994 |
| Schedule and quadratic terms | 0.71345 | 1.35623 | 1.74642 | 0.69910 |
| Game, dated access | 0.96652 | **1.03654** | 1.09536 | **0.63345** |
| Game with schedule indicators | 0.95667 | 1.03146 | 1.10578 | 0.62931 |
| Game, no reporting | 0.96652 | 1.03653 | 1.09536 | 0.63345 |
| Game, broad access | 0.96653 | 1.03666 | 1.09545 | 0.63356 |
| Game, full information | 0.96703 | 1.03535 | 1.09220 | 0.63274 |
| Game, US cost ceiling ½ | 0.98292 | 1.05634 | 1.11669 | 0.64803 |
| Game, US cost ceiling 2 | 0.96176 | 1.03064 | 1.08819 | 0.62880 |
| Game, concession reward zero | 0.95950 | 1.02771 | 1.08401 | 0.62647 |

Loss is mean negative log probability of the observed class in nats. Brier sums three squared errors per product. The primary gain, control loss less game loss, was **−0.00927** against a requirement of at least +0.01 with every chapter deletion positive. Deleting one chapter gave −0.01383 to −0.00715. The game gained in 45 chapters and lost in 48. The middle 95% of 5,000 whole-chapter resamples ran from −0.02071 to +0.00187. That range describes sensitivity to the mix of sectors. There is only one joint announcement.

The failure is concentrated in **whether to list**. That loss rises from 0.67204 to 0.68165. Conditional on listing, timing loss improves from 0.58888 to 0.58832. September versus everyone improves from 0.46156 to 0.46052. Scoring joint family events per product gives 0.88666 versus 0.89287. Removing the concession reward nearly eliminates the main deficit. With separate US schedule indicators on both sides, the game wins by only 0.00018.

The quadratic fit deteriorates most outside its sample. Even the intercepts beat all the richer models after removing overlapping industries. Between 51 and 77 industries cross the original fold boundaries. Purging them leaves 1,711–2,372 training products instead of 2,649–3,377. That comparison changes both the training size and the coverage.

The family likelihood can have multiple stationary points. A [later check](tariff_game_challenge_score.py) repeated the five primary control and game fits with BFGS from three different starts each. Intercepts began at −2.8, zero or 2.8 with random slopes of standard deviation 0.35. Across 30 restarts the penalized training objective differed from the original by at most 4.2 × 10⁻¹⁴ and held indices by less than 0.0000051. This checks local numerical stability. It gives no global optimality guarantee.

## Can it pick a product within a family?

| Ranking | Listed | September vs all | Timing if listed | Detailed swaps |
|---|---:|---:|---:|---:|
| Frozen 2018 trade score | 50.98% | 50.73% | 51.51% | 52.64% |
| Six counts | 57.30% | 70.08% | 68.68% | 50.00% |
| Family control | 59.66% | 66.55% | 66.57% | 59.38% |
| Family and schedule | 60.21% | 66.24% | 66.96% | 60.58% |
| Dated game | 59.18% | 65.88% | 66.09% | 60.82% |

The first three columns reproduce the [old comparisons](tariff-test.md#the-frozen-test) on 63,866, 18,389 and 10,076 pairs respectively. Match chapter and whether China listed the product in 2018. Average informative chapters equally (71, 56 and 51), with half credit for ties. Use each new model's relevant probability. The old score retains its original units and uses no 2019 labels, while the new fits use other sectors' 2019 decisions.

The last column pools 416 pairs across 488 products in 132 families, fixing the heading and **all six** earlier subline counts. The game scores 253 pair-equivalents against 247 for the family control and 252 with schedule indicators. Disabling reports leaves the game's ranking unchanged. Giving the 43 chapters equal weight puts the schedule control ahead, 60.44% to 60.17%. These differences give little reason to select a private-information story.

There is a real reversal on a narrower question. In a [subsequent exercise](tariff-game-allocation.md) we supplied the realized number of listings in each matched group. The game then beat the family model on held-sector probability of the actual subsets, 0.37058 versus 0.37463 nats per product. A conditional logit with **only US pressure** did better at 0.36865. The game gained where pressure varied within a group and lost where it was constant. Learning the number to be chosen in advance changes what is being predicted.

## What the identical fit conceals

Let q be the probability of a US concession and u the pressure. In one model Beijing values the concession at 2.5u q in each listed option. The rival absorbs that term at the observed move into two fixed product preferences. The physical effect of a concession still responds in both. The [prediction code](tariff_game_predict.py) checks exact equality of choice probabilities, posterior beliefs, certification rates and US losses for all **7,672** held product-states at the observed move. That equality is constructed and conditional on pressure and the assumed mixing weights.

Now change the US move and recompute the report, Chinese action and US loss. Average the 137 delayed groups and the two priorities equally.

| US pressure | Listed, responsive | Listed, frozen | US cost, responsive | US cost, frozen |
|---|---:|---:|---:|---:|
| Zero | 55.81% | 57.80% | 0.140935 | 0.146348 |
| Delay | 58.10% | 58.10% | 0.143427 | 0.143427 |
| Immediate | 65.01% | 58.98% | 0.147667 | 0.134277 |

Under immediate pressure the responsive reward makes retaliation more attractive. The chance of a concession rises to 13.50% versus 11.78% in the frozen version. Conditional on one common date chosen before learning priority, a gain of **0.006** at full pressure makes delay best in the responsive model and immediate pressure best in the frozen model. This illustrates the [whole benefit intervals and their fragility](tariff-game-menus.md#one-date-or-many). It estimates no US gain.

The [US notice, p. 2](https://ustr.gov/sites/default/files/enforcement/301Investigations/Notice_of_Modification_(List_4A_and_List_4B).pdf#page=2) gives a powerful reason to doubt the free menu. It separates tariff subheadings at a 75% Chinese share of US imports. A six-digit 2018 proxy assigns **988 of 1,036** unambiguous dates correctly. If the administrative rule fixes timing, these observations reveal no tradeoff over dates. The [choice checks](tariff-game-menus.md) show exactly how the conclusions change when zero pressure, independent dates or common rewards are unavailable.

One [further test](tariff-game-menus.md#does-the-rule-have-to-be-fixed-before-a-draw) holds total pressure fixed on every draw of a hypothetical lottery. A plan can guarantee expected savings if each product has its own unknown reward rule fixed before the draw. It loses that guarantee if each rule can respond to the realized move. Even with one common rule, an error of ±0.001 is enough to overturn the gain once a single plan must work across reporting assumptions.

## What could change the answer?

An [additional test on later exclusions](tariff-game-evidence.md) gives the strategic report score 40.35% against 82.84% for bilateral value in 2,208 matched comparisons. Grants combine application and approval. The decisive evidence would be **time-stamped applications including denials**, linked to the exact tariff subline, burden documentation, buyer volume and the agency's date of access. Freeze predictions of filing and conditional approval separately. For the US comparison, seek a change in feasible timing on the same goods before new Chinese commitments. Identify what Beijing could observe and whether it received a different concession opportunity. More conditional fits at a single pressure cannot separate the two reward rules.

## Replay

Run `just verify-tariff-game` for the saved results and 39 tests. Run `just verify-tariff-game-data .local` to rebuild the three comparisons from 35 files. Run `just verify-proofs` for the [timing inequalities](tariff-tree.md#when-can-delay-be-optimal). Lean takes the continuation costs as inputs. It does not verify the estimation or the assumed menu.

The [frozen release](../../releases/tariff-game-v1.json) records all input digests and the exact code. Use `just replay tariff-game-v1 tariff-game` for public checks, `just replay tariff-game-v1 tariff-game-data` with the restored archive, and `just replay tariff-game-v1 knowledge` for dependencies.

The separate commands below start with the public checks. The numerical exercise and raw replay need the cached scientific stack. Keep one BLAS thread for the exact digests.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds
study=research/capital-worlds
uv run --locked --offline python "$study/tariff_game.py"
uv run --locked --offline python "$study/tariff_game_challenge.py"
uv run --locked --offline python -m pytest -q "$study/test_tariff_game.py"
gamepython() { uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python "$@"; }
gamepython -m pytest -q "$study/tariff_game_exercise.py"
gamepython "$study/tariff_game_challenge.py" --root .local
```

The last command rebuilds all three comparisons offline. It needs the [25 previous files](../../releases/tariff-calendar-v1.json) at their archived paths and the [ten additional files](bargaining-awards.json) under `.local/tariff-game/v1/awards/` named by key and format. For just the primary result use `gamepython "$study/tariff_game.py" --root .local` with the original 25. [Ordinary tests](test_tariff_game.py) and [numerical tests](tariff_game_exercise.py) are separate so ordinary collection needs neither NumPy nor SciPy. The [main scorer](tariff_game_score.py) and [challenge runner](tariff_game_challenge.py) check the prediction digests, including the [conditional allocations](bargaining-allocation-lock.json). Inputs, coefficients, labels, individual policies and row probabilities remain private.
