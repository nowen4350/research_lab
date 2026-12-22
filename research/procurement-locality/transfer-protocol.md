# Can pooled rates forecast locality for a new recipient?

Exploratory protocol, committed with a [forecast digest](transfer-commitment.json) before scoring. The [earlier study](README.md) had already shown a 47% same-state rate for the full year, which includes the test months. Before fixing this split we inspected row counts, dates and missing fields, but no outcomes by group or period.

## Question

An agency is about to record a new domestic award to a recipient the model has never seen. Can the history of similar purchases forecast whether the reported performance state matches the recipient's state? The test concerns groups with little or no history.

## Data and split

- **Population.** First actions (modification zero) in the pinned FY2025 Defense archive, funded by a civilian agency, with a US recipient. Later modifications are never read. Awards known to be performed abroad are excluded.
- **Train.** October 2024 through March 2025. **Gap.** April through June, unused, allowing for the 90-day delay in publishing Defense contract data. **Test.** July through September 2025.
- **Recipients.** Recipients joined by a reported parent form one cluster. Clusters are hashed into five folds. Each test award is forecast from older awards to the other four folds.
- **Features.** Funding agency and product or service code only. A purchase group is one agency and one code. A family is a service code's first letter or a product code's first two digits. The forecast does not use dollars, recipient identity, recipient state or any performance field.

## Models

| Name | Forecast |
| --- | --- |
| `global` | Training frequency |
| `group_rate` | Raw group frequency, or the global frequency for an unseen group |
| `eb_global` | Beta-binomial group rate shrunk to one common prior |
| `eb_family` | Group rate shrunk to its family rate, itself shrunk to a common prior |

Each fold fits prior means and strengths by marginal likelihood on its own training awards. There is no tuning on test awards.

## Scoring

- **Primary.** Brier score of `eb_family` on labeled test awards with 0–4 training awards in their group, compared with `global` and `group_rate`. Transfer is supported only if the 95% interval for the difference is below zero against **both**.
- Intervals resample whole recipient clusters 2,000 times with forecasts fixed. They omit uncertainty from refitting.
- **Secondary.** All test awards, support of 0, 1–4, 5–19 and 20+, and calibration in five equal bins. A sensitivity check counts each recipient equally within a group for training and equally overall for scoring.
- **Missing places.** Forecast them, count them and bound the primary difference over both possible labels.
- Report the primary result even if it fails. Publish national aggregates only.
