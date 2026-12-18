# Which ten of fifty films should get another look?

Lock the choices before opening the paired scores. This is an offline replay on a public file. The analyst has inspected schema, coverage, ranges, design and missingness, including which finding fields were visible. There is no new reader trial or independent test cohort.

## Decision and source

[Collab-CXR](https://doi.org/10.17605/OSF.IO/Z7APQ), [Moehring et al., Scientific Data](https://www.nature.com/articles/s41597-025-05054-0), Design 3 and Table 1. Pin `data_public.txt.gz` as in [the selector](selection.py). In this release, 35 readers each read 50 films without access to AI, then the same 50 with access to AI. Half have history in both passes. Match reader, film and history status. Require all 1,750 pairs and 322 distinct films. Stop on a duplicate, absent score, inconsistent reference or unmatched record.

Use one visible, specific and consistently recorded finding, `2_airspace_opacity`. This avoids reading a hidden entry as a conscious negative call. The unit of allocation is a **whole film**. The score covers only that one finding. The first read and AI estimate are available before selecting a batch. A later AI-assisted read replaces the first score only on selected films. Assume no changes to any other read when skipping a second look.

## Fixed comparison

Give each reader ten second looks after the first fifty. Commit both lists with a single SHA-256 digest. Keep identities and lists private. Break ties by ascending SHA-256 of the JSON list `["second-read-v1", reader, film]` as encoded by Python with default separators.

1. **Disagreement** selects the ten largest absolute differences between the first probability and the algorithm's estimate.
2. **Uncertainty** selects the ten first probabilities closest to 0.5.
3. **Uniform** selects ten without replacement. Score its exact expectation with selection probability 0.2 for each read.

The primary loss is squared distance from the external US panel's mean probability (`gt_average_us`), averaged over all 1,750 pairs. Report losses and gains per 1,000 first reads. The main hypothesis is that disagreement lowers this loss relative to uniform allocation. Require a positive gain against uniform and a positive lower endpoint in the resampling check below. Compare uncertainty descriptively. No tuning.

Report the first read alone, the algorithm alone, repeating all fifty and a hindsight bound. The last chooses **up to ten** positive realized reductions in loss per reader using both the second scores and the reference. This measures headroom unavailable at decision time. Also report the recorded active seconds of the whole second reads used by each policy. Time is an additional outcome. Equal numbers of reads need not take equal time.

## Secondary checks

- Separately use probability ≥ 0.5 and the published binary reference (`gt_binary_simple_us`). Count corrections, reversals, remaining false positives and false negatives. This illustrative threshold has no clinical authority. Count shared errors of the first reader and AI. These cannot be found by routing only differences in their binary calls.
- Report the primary contrast separately by history availability. The selection rule still gets ten across the full batch. Show the contrast for each reader only in aggregate.
- For a group comparison, form independent opinions from Design 1, same film and history availability, no AI and no practice rounds. Average over possible choices of two distinct additional readers per film. Where fewer than two are available, report exclusions. When the first and second readers differ, take the third binary vote. Count extra reads, expected corrections, reversals and shared errors. This artificial vote costs a second read on every included pair, plus a tie-break on disagreements. It is a separate mechanism check with a different budget.
- Resample the 35 reader IDs and 322 film IDs independently with replacement 5,000 times (Python `Random(1701)`, sorted IDs). Apply the product of their multiplicities to paired loss differences. Report the 2.5th and 97.5th percentiles as a descriptive stability check, keeping the two lists fixed. This does not re-create new batches, resample the reference panel or remove order effects.

## Interpretation

The second pass always follows the first. Changes can reflect rereading, order, recall, fatigue and AI together. A replay cannot establish the effect of hiding hints or identify which reader would help in another practice. Expert agreement is a surrogate. A clinical benefit would require changes to decisions and follow-up, including harms, delays and workload elsewhere. No participant-level records are published.
