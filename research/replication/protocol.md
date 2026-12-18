# Which seven results should a reviewer look up?

## Decision fixed before scoring

For each of 28 published comparisons, forecast whether **the absolute correlation reported in another sample will reach 0.10**. First read four site estimates per comparison. The reviewer can then open up to seven packets, each with four more estimates of one comparison. Choose the packets together, before seeing their contents. One packet per comparison at most.

A false forecast of reaching the threshold costs two points, a miss costs one and a correct forecast costs zero. Each packet costs 0.02 points, equivalent to one miss per 50 packets. The cutoff, costs, available observations and budget are invented for this exercise. The estimates come from real studies. A large negative correlation counts just like a large positive one. Sampling noise alone can produce a crossing. We are forecasting **a reported magnitude**. This does not grade a paper's truth, check the original direction, or measure the effect of funding new experiments.

Why ask this question? A reviewer's most uncertain forecast can be quite far from the point at which they would change their decision. We can test whether attending to that difference buys anything on measurements from other sites.

## Data and separation

Use [Klein et al., Many Labs 2](https://doi.org/10.1177/2515245918810225) as compiled in [BEAR](https://github.com/wwiecek/BEAR/blob/68dd24f6066ef0c87597333e6e26f2b7a08e07a3/replications/ManyLabs2.md) from the [authors' data](https://osf.io/fanre/). Pin [the aggregate R file](https://github.com/wwiecek/BEAR/blob/68dd24f6066ef0c87597333e6e26f2b7a08e07a3/replications/data/ManyLabs2.rds) by SHA-256 `45569e8d79c9a41d65b5bddbefc9e7d4da38fd01cf493372d6a1dc005dec97d5`. Use analysis ID, sample ID, slate from filename, the reported `r` (field `b`) and its magnitude threshold only. No participant data, original effect, significance test or sample size enters the rule. Weight comparisons equally and the retained estimates within a comparison equally.

1. The table has 1,592 distinct comparison and sample pairs, 128 sample IDs and 115 source codes. To avoid obvious overlap across roles, group lowercased source codes beginning with the same one of `amity aus cas elte mturk munich ntnu occid ouhk psu seznam tamu tilburg ubc`. Leave other codes intact. Call the resulting 98 groups families. These are conservative guesses from names. They may merge distinct sites and cannot guarantee independence.
2. Within a comparison and family retain the alphabetically first full sample ID. Exclude the other 137 rows. Fix the role of a family across **all** comparisons. Take the first byte of SHA-256 of the UTF-8 string `ml2/1/` followed by the family code, modulo four. Zero gives pilot, one gives packet, two and three give evaluation.
3. The 25 pilot families supply 378 estimates (11–16 per comparison), 25 packet families supply 355 (10–14), and 48 evaluation families supply 722 (17–31). The 28 comparisons belong to two groups of tasks called slates, 13 in one and 15 in the other. Both slates occur in every role. Stop on a duplicate pair, bad correlation or missing coverage.
4. This is a retrospective analysis. The study and its aggregate conclusions are public. We inspected the identifiers, group structure, availability and published descriptions before fixing this design. We reserve the individual evaluation estimates for scoring. The same comparisons appear on both sides, so this tests **new sources for familiar questions**. It does not test new questions, future dates, or independent adjudication.

## Predictions

Write `k` for the crossings in four pilot results. Assume exchangeable Bernoulli observations given a comparison's unknown crossing rate, with an independent uniform Beta(1,1) prior for each comparison. Use the same model for every method. With `s` crossings from `n` observations the predicted crossing probability is `p = (s + 1)/(n + 2)`. Forecast a crossing exactly when `2(1 − p) < p`, so a tie favors the lower forecast.

Let `L(p) = min(p, 2(1 − p))`. The number `j` of crossings in a packet of four follows the model's beta-binomial prediction. Its probability is

$$
w_{kj} = \frac{\binom{k+j}{j}\binom{8-k-j}{4-j}}{\binom{9}{4}}.
$$

The predicted reduction in loss before paying for the packet is

$$
g(k)=L((k+1)/6)-\sum_{j=0}^{4} w_{kj} L((k+j+1)/10).
$$

| Pilot crossings | Probability | Forecast reaching 0.10 | Predicted gain from four more |
| ---: | ---: | --- | ---: |
| 0 | 1/6 | no | 0 |
| 1 | 1/3 | no | 0 |
| 2 | 1/2 | no | 1/84 |
| 3 | 2/3 | no | 1/7 |
| 4 | 5/6 | yes | 1/84 |

**Main rule** buys seven packets in decreasing order of `g`. **Stop** never buys. **Uniform** samples seven distinct comparisons at random. **Fixed list** buys the first seven by ascending SHA-256 of the UTF-8 analysis ID. **Uncertainty** buys seven in decreasing order of `p(1 − p)`. **Optional** uses the main rule up to seven, skipping gains at or below the cost of 0.02. Break all score ties uniformly. The last rule can spend less. Every policy starts with the same pilot information and uses the same decision threshold after any purchases.

## Exact replay and advancement rule

For each comparison draw four pilot families uniformly without replacement. Independently draw four packet families without replacement if selected. Draws for different comparisons are independent by design, even where the underlying research used shared sites. The target is one uniform evaluation family per comparison. Score the average over all possible draws, equally weighting the 28 decisions. No policy can inspect the unselected estimates. The evaluator can integrate over their distribution.

Count pilot and packet outcomes using the hypergeometric distribution. To integrate a ranking, condition on a comparison's pilot count. Count how many other comparisons would rank higher and how many would tie. If `a` rank higher and `t` others tie, this comparison gets a packet with probability `min(1, max(0, 7 − a)/(t + 1))`. Sum over these counts. Check the calculation by exhaustive enumeration on smaller problems. Check that each full-budget method spends exactly seven packets in expectation.

- Commit this design before evaluating. Save the code and a digest of the private predictions over all pilot and packet draws **before opening evaluation outcomes for scoring**. The converter separates the source into three inputs. The forecast step reads the pilot and packet inputs only. It integrates over possible packet contents **after** calculating each selection probability from the pilots. Keep the study inputs, predictions and per-comparison scores private.
- Primary contrast is expected total loss of uniform selection minus expected total loss of the main rule, including reading costs, per 28 decisions. Also report forecast errors by kind, changes of decision, predicted versus realized savings relative to stopping, and the other policies at the same budget ceiling. Show the break-even cost per packet for each nonempty policy holding its choices fixed.
- Advance the main rule to another dataset only if it beats uniform, fixed list, uncertainty and stop overall, and beats uniform in both slates. Splitting by slate keeps the original global choices. Treat the optional rule as secondary. Use exact comparisons before rounding. Show the range of the main contrast after deleting one evaluation family at a time, with predictions fixed. This measures sensitivity to those families. It is not a confidence interval.
- One archive, chosen task definitions, publication selection, source grouping and shared participants restrict interpretation. A new rule developed after seeing results needs a new test. A claim about actual research spending needs actual alternatives, delays, failure rates, adjudication and costs.
