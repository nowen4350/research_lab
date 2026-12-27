# Can simulation pick a better controller than deploying one for the whole robot?

## Retrospective protocol

Use one public paired comparison, [SIMPLER, Tables IV and V, PDF page 19](https://arxiv.org/pdf/2405.05941#page=19). One frozen download in `.local/robotpairs/work/`. Budget one existing controller for a job, no adaptation after seeing hardware results. Retraining and model costs are excluded. The question is whether a buyer should specialize by task, given a fixed robot. Each task family gets equal weight. Equal availability, transfer to future work and costless policy switching are scenario assumptions.

Prior exposure on 27 December 2026 UTC includes paper metadata and task structure, the reported direction of the authors’ correlation comparison against offline methods, all simulation rows and the **Octo-Small hardware row for WidowX**. That row appeared at the edge of a simulation excerpt. I had not reviewed hardware rates for Google Robot or the other two WidowX rows. This is an in-paper reanalysis, with possible researcher and simulator tuning to published results. The PDF already contains outcomes. No claim of a blind, prospective or independently held-out hardware test.

## Decisions before scoring

* **Primary** — Google Robot. Use all six rows in printed order. Use the four headline success columns, the mean for can poses, move near, mean across drawer open and close, and placement. Do not add constituent columns to their means. For this robot both simulation methods are available. Make Visual Matching primary because both robots have it. Record Variant Aggregation separately.
* **Secondary** — WidowX and Bridge. Use all three rows. Four tasks, taking final success only. Treat simulation grasp scores as an additional, deliberately incomplete decision rule. Separately show decisions on all eight tasks, equally weighted, using final Visual Matching scores only.
* On the entire set predict the controller with highest simulated success for each task. Compare against one controller chosen by highest mean simulated success across that robot's four tasks. Break ties by earlier printed row throughout. Compare both with the exact expectation of uniform random choice on that same menu. No model fitting. Freeze the parser, predictions and digest before invoking the hardware scorer.

## Score

Use published fractions at printed precision. For each setup report mean physical success under each rule, loss relative to the best hardware result per task, and the number matching a physical maximum (any tie). The primary question passes here if task-specific decisions strictly improve mean hardware success over the single simulated choice. A tie fails. Compare with uniform choice separately. Report the largest loss and the average signed prediction error on selected controllers. Do not interpret differences as treatment effects.

As prespecified diagnostics, give the mean chosen physical success at each menu size by enumerating every equally likely subset of controllers for that robot. Test whether this mean is nondecreasing. Also give the average hardware result attainable by checking the top two simulated choices perfectly, counting all such tests as free. This is a bound on this published menu. It cannot establish the value of actually running trials. Report whether deleting any single task reverses the primary comparison while retaining the originally chosen policies. Tasks, models and trials are dependent. No binomial significance tests across cells.

Stop on any digest, table, shape, range or controller-name mismatch. Disclose any parser repairs or analyses added later. Keep controller rankings, raw PDF and prediction lists private. Reproduce the public summary from the [parser and predictions](sim_choice.py) and the [prediction receipt](sim-choice-lock.json).
