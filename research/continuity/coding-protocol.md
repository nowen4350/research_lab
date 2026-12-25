# How much estimated work gets through a developer hour?

**Prediction.** The median developer’s estimate-weighted completion rate ratio is below one in the early sample and above one in the late sample.

This is a prespecified **reanalysis**. We know the [early paper’s direction](https://arxiv.org/abs/2507.09089) and [later preliminary results and cautions](https://metr.org/blog/2026-02-24-uplift-update/). We have read the data dictionaries and CSV headers but have not viewed the individual records or computed this measure. Freeze the METR [early completed file](https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs/tree/7ff2d7670235f531dff77eff58355bd77392f396) and [expanded file](https://github.com/METR/Measuring-Late-2025-AI-on-OSS-Devs/tree/55f007216a26493f0a9b7650ab3191cad7fb9e7f). Treat them as two distinct task samples. Never match IDs across files.

## Score

1. Require a unique issue ID within each file, known developer and assignment. The first file contains completed issues. For the second use only status `complete`. Require positive finite recorded minutes for both the **pre-randomization no-AI estimate** and **initial implementation**. Report attrition. Leave an experiment open on a schema mismatch.
2. For each developer and assignment, divide summed estimated no-AI minutes by summed actual initial implementation minutes. Compare access allowed over disallowed. Require at least two eligible issues per assignment per developer. Use the unweighted median of the resulting ratios, averaging the central two when needed. Use exact comparisons before rounding.
3. Require ten developers per experiment. With sufficient support, pass only if both strict directions hold. Fail if either supported comparison goes against prediction, including equality. Otherwise leave open. Run both files once for the primary result. No other filters count toward it.

Show pooled results and the under-one, over-one and at-least-two counts. Inspect the ratio on the subset with reported nonnegative post-review effort, charging that time and comparing to the same rows before charging it. Check sensitivity to single developers and the issue support minimum. In the later file show incomplete and abandoned work, the subset of new issues from original participants, and the implications of unknown lost time. Do not treat missing review minutes as zero.

Estimating work content in no-AI minutes does not guarantee comparable value. Random assignment within a study cannot repair differential completion, the choice of tasks submitted, unmeasured parallel work, selection of developers or changes between waves. No causal comparison of generations, model forecast, quality-adjusted release rate or dollar valuation is implied.
