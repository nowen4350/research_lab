# Does construction progress predict how much scheduled power is in service?

This retrospective test compares public generator plans with a later inventory. It covers new US utility-scale units regardless of customer. It does not measure data center power contracts, deliverability to a particular load or available spare capacity. A project can finish construction and still be awaiting operation.

## Budget and timing

Use eight [EIA-860M inventory files](grid-files.json), the December plans for 2022–25 and the November snapshots for 2023–26. The [provider](https://www.eia.gov/electricity/data/eia860m/) describes their preliminary coverage. The plan vintage is published after December. A few January starts could be public by release. Score the status in each file without later revisions. Take no credit for locating a project outside the file.

Fit on the first three pairs. Reserve November 2026 for one score after committing this document, the scoring code and a digest of per-generator predictions. The workbook was already downloaded and the headers checked. Training years and plan characteristics are available during development. The forecasts use only December fields and earlier outcomes. This is a test across archived reporting vintages, with one validation year.

## Cohort and outcome

Select the US Planned sheet, operation scheduled January–November of the following year, with positive nameplate capacity. Exclude the separate territory sheets. Report storage separately using MWH fuel or technology containing battery, storage or flywheel. The score and primary generation totals exclude storage. Every eligible December plant and generator ID pair must be distinct. Preserve leading zeros in generator codes.

A hit requires the same plant and generator IDs, the same energy source, exactly one entry in the November Operating sheet with status OP and no conflicting Planned entry. All other outcomes score zero. This makes the target a confirmed report. An unmatched key does not establish cancellation. Weight by **December nameplate kW** throughout. Also count those reporting operation by the original month, and those that still have at least 90% of planned nameplate capacity. These are secondary diagnostics. A later in-service month still earns a primary hit by November.

## Forecasts and decision

1. Credit every scheduled MW at 100%.
2. Use the observed operating share of all eligible non-storage MW in the training years.
3. Use the same share separately by reported December stage. Advanced means more than half built or construction complete (V or TS). Started means at most half built (U). Group all other statuses together. An unseen stage uses the pooled frequency.

Predict a lower capacity-weighted Brier score from stage than from either baseline in 2026. Require both paired differences to have upper 95% endpoints below zero. Resample whole test plants with replacement 2,000 times, random seed 860. Use sorted positions 50 and 1949 starting at zero. This interval describes sensitivity to plant composition within one year, conditional on training. It cannot measure uncertainty about later years or common regional delays.

Separately compare errors in total confirmed planned MW. Report performance excluding keys seen in earlier plan cohorts, since a delayed project can reappear. Do not change groups or fit more models after opening 2026 outcomes. If a key, unit, or file check fails, stop and report the change before re-running.
