# Do product families predict locality for new recipients in FY2026?

Protocol for `worlds.transfer`. It was committed with the [code](holdout.py) and the [FY2025 fit](holdout-model.json) before any FY2026 row was read. The FY2026 archive's name, size and published digest were known. FY2025 outcomes were already used in the [earlier test](transfer.md) and are development data here.

## Population

- **Train.** All FY2025 first actions (modification zero) awarded by Defense with a funding agency code other than 097, a recipient in a US state and a labeled place of performance.
- **Test.** The same filter in the FY2026 archive of August 6, 2026, from October 1, 2025. Awards also present in FY2025 and awards with more than one first action are dropped.
- **New recipients.** Recipients linked by any reported parent, in either year, form a cluster. A test cluster is excluded if any member appears on any FY2025 first action in the filter, including actions that were ineligible for training.
- **Outcome.** The performance state equals the recipient state on the first action. Missing states are unlabeled. Awards known to be performed abroad are removed only at scoring, because that field is an outcome.
- **Primary set.** Labeled test awards whose agency and product-code group has 0–4 labeled training awards.

## Forecasts

A group is a funding agency and product code. A family is a service code's first letter or a product code's first two digits. Training counts a recipient once within each group.

| Name | Forecast |
| --- | --- |
| `support` | One rate for each support band (0, 1–4, 5–19, 20+). It is learned by counting each training award's support without its own recipient cluster. |
| `family` | The support rate plus a shrunken family adjustment, then pooled with the target group's own history. The adjustment averages residuals from the support rate over **other** groups in the family. |
| `shuffled` | The same model with family labels permuted among groups of similar support (1, 2, 3–4, 5–9, 10–19, 20+). Unseen groups exchange labels with each other. There are 200 permutations, each tuned again. Its loss is the mean loss over permutations. |
| `support_group` | `family` without the adjustment. Secondary. |
| `global` | One FY2025 rate. Secondary. |

Two strengths are chosen from a fixed grid by leave-one-cluster-out Brier loss on sparse FY2025 awards. The grid allows no family adjustment. Nothing is tuned on FY2026.

## Test

Each recipient cluster has equal weight. The result is supported **only if** `family` minus `support` and `family` minus `shuffled` both have 95% paired intervals below zero. Intervals resample clusters 2,000 times with forecasts fixed.

**Also reported, without changing the verdict:** the rank of the real families among permutations, intervals that resample families, bounds over all missing labels, coverage and scores by support, equal weight per award, actions through April 30, 2026 (at least 90 days before the snapshot), and the share of labels that change by the award's latest FY2026 action. A vintage check trains only on actions through June 30, 2025 whose last edit precedes October 1, 2025.

**Expected before opening FY2026.** On 868 sparse FY2025 awards, leave-one-cluster-out loss is 0.2313 for `family`, 0.2393 for `support` and 0.2330 for `shuffled`. Rates and tuning saw these awards, so the gains are optimistic. We predict a lower loss than both controls, but an interval against `shuffled` that includes zero, and therefore an unsupported result.

## Order

1. Commit this file, the code, its tests and the FY2025 fit.
2. Read FY2026 features with a query that does not select any performance field or the recipient state's value. Commit a digest of all forecasts, including every permutation.
   The first run of this step crashed in a descriptive count of late edits and printed no counts or forecasts. The count was fixed in a separate commit. The model and scoring did not change.
3. Read outcomes, check the digest and score once. Publish the result whatever its sign. Label later analysis as added after scoring.
