# Do related products improve five-year forecasts?

Exploratory historical replay on [atlas-v1](../../data/collections/atlas-v1.json), release `9ff61c0987b1063221dfc078e8657d929b3e708ce848af511c5ac21ce12c0f98`. This is a follow-up to [the medical comparison](README.md). Its transitions have already been inspected and the current Atlas can revise old observations. This is not a prospective or blinded test.

Use all four-digit codes and the same eligible panel definition. For each of 2004, 2009, 2014, 2019, train on prior five-year cohorts starting in 1999 with endpoints known by the forecast year. A recorded RCA of at least one after five years is a positive. Report missing endpoints, exclude them from scoring and keep missing lagged RCA in its own group. Include a second outcome requiring at least $1 million of endpoint exports.

1. Estimate the training rate in cells defined by initial RCA (zero, positive below 0.1, then tenths), total national exports (breaks at $10B and $100B) and two-year change in RCA (negative, zero, positive, unknown).
2. Add the first two code digits as a sector, shrinking each cell toward its parent with 50 pseudo-observations. Shrink step 1 toward the overall rate with 50 too. This is the main comparator.
3. Add distance bands below 0.70, 0.70–<0.85, 0.85–<0.92, 0.92–<0.96 and 0.96 or more. The cutoffs approximate the marginal distribution seen before this run. Use the same shrinkage. Also add distance directly to step 1 to see how much the sector split matters.

Compare mean squared probability error (Brier loss) across eligible observations. Require the sector-plus-distance model to improve on the sector model in every cohort and the pooled 95% resampling interval for the improvement to exclude zero before pursuing that specification. Keep the simpler comparator if the gains vary by year. Report clinical headings separately as a descriptive subgroup.

For uncertainty, draw country and two-digit sector multiplicities independently with replacement, then use the product as a row weight for **both** fitting and scoring. Keep every year together. Repeat with countries only for sensitivity. Refit each draw. This measures instability under reweighting, with no correction for common year shocks or vintage revisions. Use a fixed seed and report completed replicates. For a time-limited run, complete paired replicates in sequence and never select draws by score. Save only aggregate results in Git.
