# Which observations should a thin estimate borrow from?

**Six panels averaged with equal weights beat a model that gave the latest estimate more weight when its reported sampling error was small.** A prior based on the same industry and size worked much better than a prior from other industries of the same size.

[Study and checks](firms.md#checks) · [Second protocol](pooling-plan.md) · [Digest](pooling-lock.json) · [Results](firm-outcomes.json)

## Separate the two questions

A buyer deciding whether to reserve service for new AI users wants to know future use. A careful estimate of an intention can still miss that outcome. We asked how accurately different rules predict the next report, keeping the prior choice visible. We saw [the earlier results](firms.md), including the manufacturing endpoints, before deciding this test. The older [Malik paper](https://arxiv.org/pdf/2505.14721#page=1) surfaced in the local abstract search and concerns adoption and plans under the earlier instrument. It is context only.

Using [BTOS sector by size data](https://www.census.gov/hfp/btos/downloads/Sector%20by%20Employment%20Size%20Class.xlsx), issue at 202609–12 and score 13 waves later at 202622–25. These are the first four collections after [a wording change](https://www.census.gov/hfp/btos/downloads/BTOS%20Content%20V5%20Core%20and%20SI%20Instrument%20-%20Cycle%202-Tagged.pdf#page=6). Omit manufacturing and mixed units. Require the same predictors for every rule, including reported errors and at least three usable observations for each prior. Of 18 × 7 × 4 = 504 potential rows, 359 qualified in 14 sectors. Only 353 had available later labels. The [sealed program](pooled_firms.py) at `0cebcff` includes every issued forecast in its digest. The public data were cached already. This was a retrospective test against later columns held aside for this comparison.

## Six rules

Let x be the reported intention, s its standard error, and m the average of the preceding five waves at the same sector and size, ignoring missing estimates. Suppose the latent intention has a normal prior centered on m with standard deviation w = 4 percentage points, and x has independent normal measurement noise of standard deviation s. The posterior mean is

    p = (s² m + w² x)/(s² + w²).

This is also the minimizer of a weighted sum of squares. It treats m as known and can be used without interpreting the priors literally. We ignored serial dependence, prior-estimation error, selection on availability and the bounded support of a share. These choices are not a model of individual decisions. The alternative prior replaces m with the mean of other numeric nonmanufacturing sectors in the same size and wave. The flat average gives each available panel, including the current one, equal weight.

| Signal | Mean absolute error in points | Mean squared error | Squared error when s ≥ 5 |
|---|---:|---:|---:|
| Current reported use | 8.412 | 121.306 | 203.857 |
| Stated intention | 6.880 | 91.691 | 169.983 |
| Preceding panels alone | 5.945 | 69.976 | 125.435 |
| Flat average | **5.841** | **67.170** | **120.143** |
| Posterior with own history | 5.916 | 68.990 | 123.126 |
| Posterior with other sectors | 7.533 | 112.900 | 212.297 |

Squared units are percentage points squared. The noisy subset contains 143 observed outcomes from 148 forecasts. Three of the four [calls](pooling-plan.md) held. The historical posterior beats intentions overall and in the noisier subset, and beats the other-sector posterior. Its loss to the flat average fails the second call. These are realized differences on dependent cells. There is no independent trial count or reported significance test.

## Allow the missing reports to disagree

For forecasts a and b the squared loss difference (a−y)² − (b−y)² is affine in the common outcome y. Its extrema on 0–100 occur at the endpoints. Assigning each missed outcome its own worst or best endpoint gives sharp pairwise ranges, holding the observed cases fixed. It is important to count the same unseen outcome for both forecasts. Each row below minimizes and maximizes a different comparison.

| Own-history posterior less comparator | Range of mean squared error difference on all issued rows |
|---|---:|
| Intention | −34.122 to −12.076 |
| Flat average | +0.142 to +4.078 |
| Other sectors | −50.847 to −30.167 |
| Intention where s ≥ 5 | −68.849 to −21.506 |

Even adversarial completion cannot change the four calls under this rule. This says nothing about the 145 never-issued rows or a new survey. The flat average and historical posterior can switch places on the noisy subset alone, an additional comparison.

## What the prior changes

After scoring, dropping each of 14 sectors or each of four origins in turn never reversed the three full-sample comparisons. Changing the assumed prior standard deviation produced the following mean squared errors.

| Prior width in points | Same cell over time | Other sectors now |
|---:|---:|---:|
| 1 | 69.41 | 183.57 |
| 2 | 68.79 | 151.33 |
| 4, fixed in advance | 68.99 | 112.90 |
| 8 | 72.83 | 87.85 |
| 16 | 80.73 | 84.65 |

A broad prior weakens the pull toward dissimilar businesses and rescues much of the loss. No width in this exploratory list beats the flat average. The ordering could change after a common shock. A test worth running on new observations would compare historical peers with sectors doing the same tasks, hold back a complete new panel and charge for purchasing too much or too little service. The available workbook cannot tell us what a supplier would offer after observing such a plan.

## What is proved

For the assumed objective, [PanelEvidence](../../proofs/ResearchLab/Economics/PanelEvidence.lean) proves `shrink` and `unique_minimum`. Its `crossover` shows why a larger forecast wins on a particular outcome only above the two-forecast midpoint. The `squared` bound shows that the endpoint search suffices. [FirmIntent.transfer and robust](../../proofs/Studies/FirmIntent.lean) check the signs on rounded scores and the four conservative margins. The [scorer](firm_scores.py) sums rational predictions exactly and rounds the missing-outcome ranges outward to millionths before the Lean comparison. Deriving those margins from the survey depends on the [private replay](firms.md#checks).
