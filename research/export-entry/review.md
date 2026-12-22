# Which missing observations could change the decision?

We prepared **728 private queries** for a second reporting source. All come from the [sustained export comparison](persistence.md). The [lock](review-lock.json) records the digest and counts. This is a sampling and reconciliation plan. No external record has been accepted.

| Cases | Count | Why include them? |
|---|---:|---|
| Unresolved, industry weight higher | 120 | A positive narrows the lead of the direct sort. |
| Unresolved, direct weight higher | 368 | A positive widens that lead. |
| Fully observed positive controls | 120 | Check whether another source can reproduce sustained exports. |
| Fully observed negative controls | 120 | Check whether differences create spurious successes. |

The remaining 122 unresolved rows have equal selection probabilities. They cancel in the paired comparison. Controls use the lowest deterministic hashes within each class among fully observed cases with unequal selection weights. This is a balanced audit sample. It cannot estimate the population frequency of a successful export. The 728 requests cover 189 economies or territories and 537 four-digit headings. Their 2,184 annual lookups include observed and unobserved years.

## Reconciliation before scoring

1. Record the source publication, vintage, trade system, yearly valuation, classification revision and mapping to the Atlas identifier. Keep ambiguous territories, re-exports, missing partner coverage and revisions visible. Treat a missing value as unresolved.
2. Record each year's evidence without revealing the selected queue. A compatible export value below $1 million can disqualify a case. A larger value alone cannot prove a success. RCA also depends on consistent exporter and world totals. Use [Harvard's definition](https://atlas.hks.harvard.edu/glossary/) and document denominator coverage.
3. Report coverage and disagreement on controls separately for each year, classification and group. Resolve comparability problems before filling gaps. Where the two sources may use common inputs, record the overlap and avoid counting their agreement as independent evidence.
4. Recompute the paired difference with selection weights fixed. Use the original [decision criterion](persistence-protocol.md). A second source could narrow bounds while the 2009 cohort still disagrees.

The local [Comtrade collection](../../data/collections/clinical.md) covers selected US imports in 2024. The audit requires exports from multiple reporters and years. Public preview probes did not establish comparable HS92 coverage. No preview data entered this analysis.

## Replay

With the core Atlas release cached, the first command repeats the gap checks and prints only the digest and aggregate counts. The second writes the masked request list to the ignored path `.local/atlas/review-v1.jsonl` after verifying the lock. It refuses to replace a different packet.

```sh
python research/export-entry/gap_review.py | diff - research/export-entry/review-lock.json
python research/export-entry/gap_review.py --write
```

Each row contains a deterministic token, Atlas country ID, ISO code, HS92 heading and the three requested years. The packet excludes the expected labels and both policies' weights. A reader with access to the public code and underlying warehouse could reconstruct them.
