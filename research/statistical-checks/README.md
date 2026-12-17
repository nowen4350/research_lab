# Which results deserve a closer read?

An estimate outside its printed confidence interval is a useful place to start reading. A different comparison, transcription error, rounding convention, or correction can change how to interpret the passage. The screen makes a review queue. A match alone cannot establish an error.

## Run the queries

Follow the [PubMed guide](../../data/pubmed/) to prepare a native database and set `PUBMED_ROOT`. From the repository root, use the demo or a full snapshot.

```bash
data/pubmed/sql < research/statistical-checks/interval_counts.sql
data/pubmed/sql < research/statistical-checks/citation_rank.sql
```

The synthetic demo has two screened records. One contains an intentionally mismatched p-value. Several searches below require at least 100 distinct citing records and correctly return no results on the demo. For a real five-file sample, add `--sample` to the launcher.

## What gets counted

The [screen](../../data/pubmed/warehouse/screen.py) selects a subset of 1990–2020 abstracts using study design, adjustment, ratio, and interval language. It excludes selected publication types. Citation counts are distinct other PMIDs that reference a record within the snapshot. Coverage depends on which references are present. The count is a way to prioritize reading.

The [interval parser](../../data/pubmed/warehouse/intervals.py) pairs adjacent estimates and labeled 95% intervals. It allows for rounding at the last printed digit and checks for reversed limits, estimates outside the interval, and selected disagreements between a p-value and whether the interval includes 1. The optional log-Wald calculation is an approximation. Check the actual model, contrast, and test in the paper.

| Question | Query |
| --- | --- |
| How many studies have a checkable pair? | [Counts](interval_counts.sql) and [highly cited fragments](intervals.sql) |
| Could the estimate and interval be on different scales? | [Repeated scale clues](ratio_scale.sql) |
| How unusual is the citation count for that year? | [Year-relative rank](citation_rank.sql), including ties and uncited records |
| Do flag rates vary with citation volume? | [Raw bins](flags_by_citations.sql) and [comparison within shared strata](flags_standardized.sql) |
| Which papers mention design limitations? | [Confounding language](confounding.sql), [time-related bias](time_bias.sql), and [example topics](shortlist.sql) |
| Is there a linked notice to investigate? | [Title-based correction search](corrections.sql) |

The denominator for a flag rate matters. Report how many records were screened, how many yielded a parseable pair, and how many pairs had an adjacent p-value. A paper can discuss a bias because the investigators dealt with it. Read the methods, look for a correction, and record unresolved judgments.

[Choosing the next source](../../concepts/evidence-selection.md) sketches how to prioritize further checks under a time budget.
