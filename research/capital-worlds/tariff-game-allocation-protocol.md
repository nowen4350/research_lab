# Which products fill a known number of places?

Post-primary, exploratory. This question arose **after** the [held-sector failure](bargaining-results.json), the [exclusion checks](tariff-game-evidence.md) and inspection of the following contrasts. The game overpredicted listing under immediate pressure and underpredicted it at zero. Of 194 pairs matching heading and all six earlier subline counts with immediate versus zero pressure, only the first was listed in 35 cases and only the second in five. With immediate versus delayed pressure the counts were eight and zero out of 42. Other matches and sizes have also been examined. These outcomes influenced the design. No causal contrast or new prospective claim.

## Give every model the same extra observation

For each four-digit family and identical six counts, tell the analyst exactly how many six-digit groups were listed on either date. Withhold **which** ones. This removes variation in the number chosen, which is the largest failure in the main study. A real forecast would not have these totals. The primary comparison and policy calculations stay unchanged.

Of 2,368 strata, 148 have a nontrivial allocation, with 240 listed out of 488 products in 132 families and 43 chapters. They generate the original 416 pairs. Score the **whole subset** once per stratum. Report separately the 29 strata with differing US pressure (119 products) and 119 with constant pressure (369). Include held sectors and the refit on all products.

## Conditional distributions

Use the [sealed state probabilities](bargaining-prediction.json) for the main family control, schedule control, game, game with schedule, no reporting, broad access, full information and no reward. Sum the two listed probabilities. Given priority z, multiply the independent probabilities of listing the selected products and omitting the rest. Average those joint probabilities across the two priorities **before** normalizing across all subsets of the known size. Use only this stratum's total. No other sibling labels enter. When priority shifts every listing log odds in the stratum by the same amount, it cancels on conditioning. Verify this numerically under silence.

Also compare uniform assignment and four conditional logits. Use pressure u alone, X alone, X plus u and X plus the four schedule indicators, using the [original features](tariff-game-design.md#fits-and-scores). The index of a subset sums its product indices. Fit the conditional log likelihood over informative training strata, dividing by the number of their products, with 0.005 times half the squared norm as penalty. Standardize on all training products and clip at five as before. An intercept would cancel. No tuning. Use chapter modulo five as in the original game. Freeze all subset probabilities and their digest before computing these new scores.

## Comparison

Divide the total negative log probability of the selected subsets by the number of informative products. Also rank by conditional probability of inclusion on the 416 pairs with billionth precision and half credit for ties. For each comparison, calculate how the held-sector loss advantage over the game changes under deletion of one chapter, without refitting. To claim a stable conditional advantage the game would have to win against the primary family control and **all four** conditional logits overall and in every chapter deletion. Check the differing-pressure subset separately. Preserve any reversals even when the overall criterion fails. The pair counts are descriptive and share products.

Include the exploratory pressure-specific decomposition of the original losses and the earlier paired contrasts that motivated this test. They reuse the original held predictions. The conditional test uses no additional data and no new policy counterfactuals.
