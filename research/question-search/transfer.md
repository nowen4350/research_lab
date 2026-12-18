# The same search on 30 ICU summaries

**The small lead repeated.** With five reads, boosting words for the question at hand found a definitely relevant article for **11 of 30** new cases. Searching the summary alone found one for **nine**. The wrong question type got seven. This meets the [criterion set before scoring](transfer-protocol.md), but the ungraded articles leave the sign uncertain.

[First 60 cases](README.md) · [Frozen inputs and rankings digest](transfer-commitment.json) · [Aggregate results](transfer-results.json) · [Plan a review](review.md)

## What changed?

The [2016 NIST track](https://trec.nist.gov/data/clinical2016.html) moved to summaries derived from de-identified ICU admission notes. The [organizers](https://trec.nist.gov/pubs/trec25/papers/Overview-CL.pdf) describe how these were prepared. We used only the short summaries and question types. All 30 summaries were distinct from the first 60 after ignoring case and whitespace.

We kept the old article collection and the four search rules fixed. We verified identical indexed IDs, software versions, snapshot and exclusion counts, then checked all 120 lists of 100 papers. The new search took 235 seconds, peaking at about 6.2 GiB of resident memory. We published the [plan](https://github.com/nowen4350/research_lab/commit/391dbaa0c3411274d763f4318fe76937d7a835ed) and [ranking digest and comparison](https://github.com/nowen4350/research_lab/commit/f9f58ae976605d437569b5716bfcb4a661cefcf1) before downloading 2016 judgments for scoring.

| Method | Cases with a definite first read | Cases with a definite match in five | Judged slots, out of 150 | Cases with either positive grade in five |
| --- | ---: | ---: | ---: | ---: |
| Summary | 5 | 9 | 111 | 14 |
| Question type | 5 | 11 | 112 | 17 |
| Wrong question type | 2 | 7 | 116 | 16 |
| Citations among candidates | 5 | 10 | 111 | 15 |

The question rule changed the set of five in 22 cases. By the primary measure it gained two cases, lost none and tied in 28. Diagnosis tied at four, testing improved from four to five, and treatment improved from one to two, each out of ten. The first-read count stayed flat. Restricting to the first five judged results among the 100 candidates gives 12 vs 11, with two gains and one loss. Filtering like this requires knowing judgment availability in advance.

## Where a better method could help

The organizers expanded the 2016 article collection to about 1.25 million. Our smaller fixed library could reach only 1,284 of 2,050 known definite case and article pairs. We cannot compare these scores directly with official runs or attribute the difference between editions to case mix alone.

| Stage | Definite pairs remaining | Cases with at least one |
| --- | ---: | ---: |
| All 37,707 judgments | 2,050 | 30 |
| On the earlier eligibility list | 1,303 | 30 |
| Available in the local search index | 1,284 | 30 |
| First 100 candidates per case | 129 | 22 |
| First five after the question boost | 14 | 11 |

Every case had a known match somewhere in the index. **Eight** lost every known match before reranking. **Eleven more** had a known match in the 100 but missed it in the first five. Only 1,129 of 3,000 candidate slots were judged. A new study should measure candidate coverage and ordering separately, using equal reading budgets and fresh cases.

## What is still unresolved?

Across both sets of five, 50 case and article pairs had no grade. Of these, 27 across ten cases can change the difference. If we fill in missing judgments consistently for papers in both lists, the question rule could finish **six behind to nine ahead**. This is sensitivity to missing data. It says nothing about patient outcomes or the size of any advantage on other cases.

After scoring we asked how quickly independent reviewers might resolve the comparison. [The most favorable answers](review.md#how-many-reviews-could-be-enough) require at least seven reviews to establish a strict lead or nine to rule it out. A [planner that updates its assumptions](transfer-review.md) needs 12.97 reviews on average under one hypothetical model. Some answers require all 27. No independent ratings have been added.

## Reproduce

Continue in the environment from the [first run](README.md#reproduce). The same `RUN` can hold both comparisons. The new inputs are fetched separately from their grades. Downloaded notes and descriptions are discarded in memory before the short summaries are saved.

```bash
mkdir -p "$RUN/transfer"
python "$STUDY/materials.py" "$RUN/inputs" --transfer
python "$STUDY/rank.py" "$PUBMED_ROOT/native/full.duckdb" "$RUN/inputs" --transfer \
  > "$RUN/transfer/predictions.json"
python "$STUDY/commitment.py" "$RUN/inputs" "$RUN/transfer/predictions.json" --transfer \
  > "$RUN/transfer/commitment.json"
cmp "$RUN/transfer/commitment.json" "$STUDY/transfer-commitment.json"
python "$STUDY/score.py" "$RUN/inputs" "$RUN/transfer/predictions.json" "$RUN/grades" \
  --transfer --fetch --check --budget --queue "$RUN/transfer/review.json"
just verify-search "$RUN"
```

The last command rechecks both runs offline. It verifies the saved predictions, published scores and review calculations. It needs neither the full-text service nor a rebuild of the index. With the default private layout, use `just verify-search` from the repository root.
