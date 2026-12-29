# Can the game say which products fill a known number of places?

**Yes against the family control, but a single pressure coefficient does better on log loss.** Give each model the number Beijing listed within each group of products with matching family and history. On sectors excluded from fitting, the game scores **0.37058**, the family model **0.37463** and a conditional logit using just US pressure **0.36865** nats per product. This is a smaller task than the [main test](tariff-game.md). The number of places is learned from the outcomes.

[Additional protocol](tariff-game-allocation-protocol.md) · [Prediction receipt](bargaining-allocation-lock.json) · [Results](bargaining-allocation.json) · [Replay](tariff-game.md#replay)

## Why condition on the number listed?

The [original scores](bargaining-results.json) showed a failure to predict which groups Beijing would list. The following decomposition of those same sector-held predictions led to this check. Positive gain means lower loss for the game than for the family control.

| US list status | Chinese listings | Observed | Family | Game | Game gain, three classes |
|---|---:|---:|---:|---:|---:|
| No additional pressure | 1,641 / 2,666 | 61.55% | 57.90% | 55.07% | −0.00818 |
| Delayed | 73 / 137 | 53.28% | 59.19% | 58.10% | +0.00292 |
| Shared dates | 84 / 134 | 62.69% | 62.62% | 63.49% | −0.00627 |
| Immediate | 516 / 899 | 57.40% | 61.10% | 66.73% | −0.01479 |

The raw immediate group is 4.16 percentage points **less** likely to be listed than the zero group. Now compare products with the same four-digit heading and exact counts of sublines on each of six earlier Chinese tariff lists. The sign reverses.

- **Immediate versus zero.** Across 194 pairs (247 products, 65 families), only the immediate product was listed in 35 pairs and only its counterpart in five. Including ties gives a 15.46 point difference, ranging from 9.89 to 18.35 when dropping any one of 32 chapters. The game predicted 10.46 points, the family model 1.80 and the schedule control −0.49.
- **Immediate versus delayed.** Across 42 pairs (68 products, 26 families), the corresponding counts were eight and zero. The 19.05 point difference ranges from 15.38 to 21.05 on deleting any of 18 chapters. The game predicted 6.83 points against 0.64 for the family model.

These matches retain pairs with neither or both listed. They change the population and reuse products. Even precise matching on prior Chinese history cannot equalize US supply dependence, the [timing rule](tariff-game-menus.md#where-the-choice-set-can-fail), eligibility or unobserved product preferences. These associations give no causal effect of pressure.

## Set aside the number of places

After seeing those contrasts we fixed the [new comparison](tariff-game-allocation-protocol.md) at `7426366` and committed [all new subset probabilities](bargaining-allocation-lock.json) by digest at `e03bb29` before scoring them. The outcomes and the original 416-pair results were already known.

The 3,836 products form 2,368 strata with identical heading and list counts. Only **148** have both listed and omitted goods. They cover 488 products, 240 listed, in 132 families and 43 chapters. The largest informative stratum has nine goods. For each stratum supply its realized number k of listings and ask which subset of size k Beijing chose. Do this separately for each stratum without using other sibling outcomes. The comparisons between sectors use the same chapter holdouts as the main study.

Let pᵢ(z) denote the sealed probability of either listing date under the family's priority z. Compute the probability of the entire chosen subset S under each priority,

    P(S | z) = ∏ᵢ∈S pᵢ(z) ∏ⱼ∉S (1−pⱼ(z)).

Sum over the two equally likely priorities. Divide by that sum over **all** subsets of the observed size. This updates the state probabilities given k. A common shift z to listing log odds contributes the same factor to every subset once k is fixed. It cancels exactly for the two family controls and for the game without reports. With reports the verification incentives can depend on priority. The [prediction code](tariff_game_allocation_predict.py) checks cancellation in the former cases. The [tests](tariff_game_exercise.py) include a counterexample to conditioning separately before averaging with fixed weights.

Also fit conditional logits directly on the subset decision. Each possible subset has index equal to the sum of its product scores. Compare a single coefficient on pressure u, [all public variables X](tariff-game-design.md#fits-and-scores), X plus u, and X plus four US schedule indicators. Fit only on informative training strata. Normalize features on all training products. Use the original penalty of 0.005 times half the squared norm, with likelihood divided by informative training products. Refit these models on the same groups they score to measure overfitting.

## Where the gain comes from

The [scorer](tariff_game_allocation_score.py) sums negative log probabilities of actual whole subsets and divides by informative products. Lower is better. Compare with the ranking by conditional probability of inclusion in the chosen subset. Ties at billionth precision receive half credit. No pair counts as a separate likelihood observation.

| Model | Refit | Held sectors | Pressure varies | Pressure constant | Held rank, 416 pairs |
|---|---:|---:|---:|---:|---:|
| Uniform subset | 0.37356 | 0.37356 | 0.39349 | 0.36713 | 50.00% |
| Family control | 0.36734 | 0.37463 | 0.41420 | **0.36187** | 59.38% |
| Family and schedule | 0.36625 | 0.37468 | 0.40693 | 0.36429 | 60.58% |
| Game | 0.36294 | 0.37058 | 0.38576 | 0.36568 | 60.82% |
| Game with schedule | 0.36681 | 0.37546 | 0.39927 | 0.36778 | **62.26%** |
| No reports | 0.36291 | 0.37055 | 0.38565 | 0.36568 | 60.82% |
| Full disclosure | 0.36271 | 0.36925 | 0.38286 | 0.36486 | 61.06% |
| No concession reward | 0.36651 | 0.37376 | 0.40980 | 0.36214 | 60.34% |
| Conditional, u | 0.36610 | **0.36865** | **0.37335** | 0.36713 | 52.16% |
| Conditional, X | 0.34874 | 0.39596 | 0.43079 | 0.38473 | 54.81% |
| Conditional, X and u | 0.34166 | 0.39422 | 0.41599 | 0.38720 | 54.81% |
| Conditional, X and schedule | **0.33539** | 0.39771 | 0.43310 | 0.38630 | 57.69% |

Only **29 strata** have different pressure levels, with 119 products in 28 families and 16 chapters. On these the game gains 0.02844 over the family control. It wins 69.60% of the 125 comparisons against 56.00% for the family control and 57.20% for pressure alone. On the 119 constant-pressure strata with 369 products and 291 comparisons it loses 0.00380 to the family control. Pressure alone must give uniform probabilities there.

Overall, the game's gain against the family control stays between 0.00192 and 0.00626 on deleting a chapter. Against pressure alone it runs from **−0.00771 to +0.00770**. The game fails the additional requirement to beat the family control and all four conditional logits throughout. The strongest conditional refit has the worst held loss. Ranking and assigning probability to whole selections reward different behavior.

The result sharpens the original failure. The strategic specification can reproduce some sorting by pressure when the number chosen is supplied. A much simpler association captures that pattern too. Turning off reports hardly matters, and the frozen rival still produces the same observed probabilities. To turn this into a usable prediction, obtain the actual choice sets and any quotas **before** the next decision and forecast both their sizes and their membership.
