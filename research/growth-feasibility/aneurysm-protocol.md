# Protocol for the aneurysm scan test

Written after exploring the development half and before any held-out reading was compared with a prediction.

**Question.** Given the latest scan, which one earlier scan improves the forecast of a later reading more: one from under 0.3 years before, or one from at least 0.75 years before?

**Data.** The `aneur` table in the public [msm 1.9 package](https://cran.r-project.org/package=msm), 4,337 rows for 838 men. The SHA-256 is fixed in [the loader](aneurysm_data.py). Keep measured sizes from the first at or above 30 mm until the first missing size or the first 29, which stands for "normal" without a measurement. Drop the constructed row at age 60.

**Split.** A hash of the participant number sends half to the held-out group. The table names no sites, so none can be held out. While planning, only held-out counts of scans at or above 30 mm were seen.

**Models.** Size changes linearly with normal reading error. Compare error only, a common rate, a varied rate, and a varied rate with random wander. Fit by maximum likelihood on the development half. The varied-rate model supplies the main comparison.

**Target.** For each latest scan, the first reading 0.75 to 2.5 years later. Compare the near and far scans only where both exist, on the same targets.

**Main measure.** Difference in log score, far minus near. Average within participant, then across participants. Take a 95% bootstrap interval over participants. Success is an interval above zero. An interval that includes zero is inconclusive. The development interval was −0.01 to 0.24 from 22 participants, so a small effect could be missed.

**Error.** In the development half, 141 scan pairs under 0.3 years apart give a reading error SD of 3.7 mm, or 2.1 mm by a robust estimate. The tails are heavy, so normal intervals may fail. Report both estimates for the held-out half. These are separate visits, not repeat readings of one image.

**Also report.** Coverage of 90% intervals, absolute error, predicted and observed shares at or above 45 mm, average loss when a miss costs 1, 4 or 9 false flags, and scans with no target. The 45 mm line is a category boundary in the source table. It is used only for scoring. Score people first seen at 40 mm or more with a model fitted only to those first seen below 40 mm, as a severity shift.

**Freeze.** [The lock](aneurysm-lock.json) holds the fitted values and a digest of all held-out predictions. Scoring stops if the digest differs. Individual rows stay private.
