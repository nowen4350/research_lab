# Do related products improve five-year forecasts?

Exploratory historical replay on [atlas-v1](../../data/collections/atlas-v1.json), release `9ff61c0987b1063221dfc078e8657d929b3e708ce848af511c5ac21ce12c0f98`. This is a follow-up to [the medical comparison](README.md). Its transitions have already been inspected and the current Atlas can revise old observations. This is not a prospective or blinded test.

Use all four-digit codes and the same eligible panel definition. For each of 2004, 2009, 2014, 2019, train on prior five-year cohorts starting in 1999 with endpoints known by the forecast year. A recorded RCA of at least one after five years is a positive. Report missing endpoints, exclude them from scoring and keep missing lagged RCA in its own group. Include a second outcome requiring at least $1 million of endpoint exports.

1. Estimate the training rate in cells defined by initial RCA (zero, positive below 0.1, then tenths), total national exports (breaks at $10B and $100B) and two-year change in RCA (negative, zero, positive, unknown).
2. Add the first two code digits as a sector, shrinking each cell toward its parent with 50 pseudo-observations. Shrink step 1 toward the overall rate with 50 too. This is the main comparator.
3. Add distance bands below 0.70, 0.70–<0.85, 0.85–<0.92, 0.92–<0.96 and 0.96 or more. The cutoffs approximate the marginal distribution seen before this run. Use the same shrinkage. Also add distance directly to step 1 to see how much the sector split matters.

Compare mean squared probability error (Brier loss) across eligible observations. Require the sector-plus-distance model to improve on the sector model in every cohort and the pooled 95% resampling interval for the improvement to exclude zero before pursuing that specification. Keep the simpler comparator if the gains vary by year. Report clinical headings separately as a descriptive subgroup.

For uncertainty, draw country and two-digit sector multiplicities independently with replacement, then use the product as a row weight for **both** fitting and scoring. Keep every year together. Repeat with countries only for sensitivity. Refit each draw. This measures instability under reweighting, with no correction for common year shocks or vintage revisions. Use a fixed seed and report completed replicates. For a time-limited run, complete paired replicates in sequence and never select draws by score. Save only aggregate results in Git.

## What the historical predictions showed

**Do not use this distance split on top of the industry model.** In all four cohorts, splitting an industry cell again by distance made probability errors slightly worse. Without industry, distance improved the pooled score but the direction varied. This test evaluates one way of using the feature. It cannot rule out a smoother or better-calibrated specification.

| Baseline | Complete outcomes | Crossings | Sector model benefit from distance | Simpler model benefit from distance |
| --- | ---: | ---: | ---: | ---: |
| 2004 | 181,719 | 10,429 | −0.031 | +0.169 |
| 2009 | 185,377 | 8,788 | −0.110 | −0.043 |
| 2014 | 190,199 | 8,011 | −0.085 | −0.018 |
| 2019 | 189,752 | 7,608 | −0.088 | +0.067 |
| Pooled | 747,047 | 34,836 | −0.079 | +0.043 |
| Medical subset | 6,948 | 232 | +0.115 | +0.095 |

Benefits are reductions in Brier loss multiplied by 1,000. The sector model went from 41.020 to 41.099 overall and from 29.152 to 29.037 in the previously explored medical subset. Requiring $1 million in endpoint exports leaves 21,687 events and gives −0.061 overall, +0.033 in that subset. Of 793,179 starting observations across the four evaluation years, 46,132 lacked endpoints. Missingness could be informative. Another 169,064 complete observations from the 1999 baseline provided the initial training history. No model uses outcomes ending after its forecast date.

**Separating fitting from scoring.** Reweighting the training observations changes effective cell sizes and therefore the impact of shrinkage. After seeing that the refitted resampling distribution was displaced from the point estimate, we added a [fixed-model check](fixed_fit.py). Holding fitted probabilities fixed and changing only the scoring population gives a 95% range of −0.111 to −0.047 per 1,000 with country and sector weights. For the medical subset, country weights alone give −0.004 to +0.240. The subset advantage remains uncertain. These [5,000 fixed-fit draws](fixed.json) use the same seed sequence as the paired refits and include the simpler comparison.

## What happens when we refit?

All 5,000 paired draws finished. The table reports the middle 95% of changes in Brier loss per 1,000, with the median in parentheses. For the first comparison we add distance to the sector model. For the second we add distance to the simpler baseline. Positive numbers indicate improvement.

| Resampled units and endpoint | On top of sector | On top of simple |
|---|---:|---:|
| Countries, crossing | −0.271 to −0.161 (−0.210) | −0.048 to +0.057 (+0.006) |
| Countries and sectors, crossing | −0.575 to −0.316 (−0.426) | −0.135 to +0.016 (−0.055) |
| Countries and sectors, $1M crossing | −0.425 to −0.213 (−0.301) | −0.093 to +0.043 (−0.023) |
| Countries, medical headings | −0.182 to +0.185 (+0.004) | −0.163 to +0.299 (+0.062) |

These are stress tests. The two-way median of −0.426 differs substantially from the original estimate of −0.079. Duplicating and dropping country and sector histories changes the training counts relative to a fixed prior of 50. Using the same weights to score and refit also changes which observations matter most. The refit ranges describe the reweighted experiments and should not be read as calibrated confidence intervals around the unweighted gain. The [fixed-fit results](fixed.json) isolate a change in scoring weights alone.

After an eight-draw pilot we restarted the sequence with the same seeds and recorded additional country-only results by year and medical subset. The pilot contributes no extra observations. Each of the 5,000 [paired refits](forecast.json) includes both endpoints. The country-only draws retain results by period. Computing the full sequence took about 155 minutes on this host at low priority.

The [shared adjustment](transfer.md) did better on probability error. Its [budgeted shortlist](leads.md) failed the more demanding decision criterion.

## Replay

Use the locked Python environment from the repository root with the [Atlas core](../../data/collections/atlas-v1.json) cached. The quick check verifies all cohort counts and point estimates. The second command replays fixed forecasts.

```sh
python research/export-entry/check_forecast.py
python research/export-entry/fixed_fit.py | diff - research/export-entry/fixed.json
```

For a full rerun choose a new private log path. The script refuses to overwrite one. The final line independently regenerates 12 selected draws and checks the complete log's quantiles. Add `--stride 25` to regenerate every 25th draw plus the last one.

```sh
mkdir -p .local/atlas
python research/export-entry/atlas_forecast.py --draws 5000 --log .local/atlas/new-draws.jsonl | diff - research/export-entry/forecast.json
python research/export-entry/check_forecast.py --log .local/atlas/new-draws.jsonl
```

Coverage rows give baseline year, eligible rows, complete outcomes, crossings, crossings above the dollar floor and missing lagged RCA. Each point row gives complete outcomes, events and four raw losses in model order. Interval arrays report the two gains in table order at the 2.5th, 50th and 97.5th percentiles before multiplying by 1,000.
