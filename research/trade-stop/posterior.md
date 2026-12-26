# What fraction of posterior draws satisfy a Lean statement?

**For one uncertain input, check the exact threshold first. For several inputs, prove a fast decision rule once and run it on joint draws.** The [counter](../../proofs/CountPosterior.lean) takes numbers from the [sampler](posterior.py). Lean evaluates the conditions and counts true and false. Every audit, stock distribution and dependence pattern here is hypothetical. These are tests of the method.

## Results

For the [million-unit cooling order](materials.md#feasibility-of-the-additional-order), can some mix of two reference designs fit both budgets? For the [supplier comparison](selection.md#who-accepts), does paying for an additional 2,092 slots improve worst regret? The right column sums the full discrete posterior in Python, independently of the Monte Carlo estimates.

| Condition | True | False | Sample | Exact probability, rounded |
| --- | ---: | ---: | ---: | ---: |
| Only copper varies | 45,133 | 54,867 | 45.133% | 45.024% |
| Both stocks rise together | 88,667 | 11,333 | 88.667% | 88.545% |
| Stocks independent | 97,288 | 2,712 | 97.288% | 97.263% |
| One stock rises as the other falls | 100,000 | 0 | 100% | 100% |
| Signed orders, uniform prior on failure count | 83,941 | 16,059 | 83.941% | 83.641% |
| Same signed orders and audit, prior favors more failures | 30,898 | 69,102 | 30.898% | 30.674% |

[Exact fractions, seed and draw digest](posterior.json). The 100% result follows from enumerating the support. Seeing zero sampled failures alone could not establish it.

## What the posterior means

For a finite population of N items let k be the unknown number with a property. Inspect m at random without replacement and observe y with the property. Conditional on that inspection design, use the [hypergeometric likelihood](https://www.itl.nist.gov/div898/software/dataplot/refman2/ch8/hyppdf.pdf#page=1). The denominator is constant in k. Here C counts combinations.

```text
weight(k) = prior_weight(k) × C(k,y) × C(N−k,m−y)
P(statement | audit, model) = sum of weights where true / sum of all weights
```

Sample from integer weights with replacement. Each draw represents a possible state **of the same audited population**. The reported fraction estimates the [expectation of an indicator](https://mc-stan.org/docs/2_25/stan-users-guide-2_25.pdf#page=300). A new future batch would require a predictive model. Self-selected inspections would require another likelihood. Partial pooling or a more precise sampler cannot fix that selection error on its own.

## Physical stocks

Assume 20 prospective one-tonne copper lots. Take a uniform prior on their qualified count K from 0 to 20. Two of four inspected qualify. All qualified lots, including the two inspected, can be used. K has support 2 through 18 and mean 10. With the original steel budget, the exact cutoff is **10,114,320 extra grams**. The mean alone fails. The posterior assigns probability 1018/2261 to at least 11 qualified lots.

Now add 20 possible seven-tonne steel lots. Give their qualified count the same marginal posterior. Compare three possible joint distributions after the evidence. The count is K, an independent draw J from the same weights, or 20−K. Symmetry preserves the marginal distribution of steel in the last alternative. No second likelihood is applied to K. These choices stress dependence. The audit cannot identify which relationship holds. The mean quantities fit the order in all three cases, while the exact probabilities differ by over 11 percentage points.

[Studies.CoolingMix.canComplete_iff](../../proofs/Studies/CoolingMix.lean) proves that for any extra copper and steel in whole grams, `canComplete` returns true exactly when integer quantities summing to one million satisfy both bills. It chooses the largest quantity of design A allowed by steel, minimizing copper. The independent Python calculation starts with the smallest A allowed by copper. The theorem `copper_only` recovers the earlier cutoff. We keep both base budgets, the component scope, sufficient labor and the freedom to choose the mix **after** observing supplies. Committing to one design mix before delivery asks a different question.

## Supplier selection

Among 100 eligible suppliers, 10 would fail and 50 sign. A hypothetical random audit finds one failure in ten signed additions. The unknown total X among all signers ranges from zero to ten before the audit. Compare a prior uniform on this count with one weighting x by 2 to the power x. The latter deliberately stresses selection. Neither prior is estimated. A uniform prior on counts differs from drawing signers at random.

Lean evaluates [worst regret on the signed orders](../../proofs/Studies/AwardSelection.lean) against keeping the base contract. Python checks the equivalent inequality 6X < 50. Full payment for failures and discovery before stocking are essential assumptions. More draws narrow simulation error around each answer while leaving a 53 percentage point difference between priors.

The probability of improvement and the size of the improvement answer different questions. For expected regret the earlier formula 5,230 + 6,276 E[X]/50 needs only a mean. To count the chance of improvement we need the probability of at most eight failures.

## Replay

Run `just verify-posterior` with cached Lean packages and the locked Python environment. Run `just verify-proofs` for the library and bill checks. With the two study modules built, `python3 research/trade-stop/posterior.py --seed 13 --draws 100000` runs a fresh simulation. Reference seed 4332026. The six columns share draws within a row. For independent rows the Monte Carlo standard error of a proportion is at most 0.1582 percentage points at this sample size. This covers sampling noise only.

The Lean runner rejects empty, malformed and out-of-support input. It reads four counts per row and evaluates six decisions, with no true or false labels in its input. The Python check compares the six tallies on the same draws and computes exact probabilities by enumeration. The kernel verifies the decision rules. The sampler, audit design, posterior weights, runner and exact enumeration remain separate computational or modeling assumptions.

The local abstract search used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, all dates, five results per query. `"posterior predictive" "formal verification"` and `"probabilistic programming" "Lean" "Bayesian"` returned zero. `"beta-binomial" "reliability"` returned 24 records. None inspected supplied joint inventory data.
