# Which results deserve a closer read?

An estimate outside its printed confidence interval is a useful place to start reading. A different comparison, transcription error, rounding convention, or correction can change how to interpret the passage. The screen makes a review queue. A match alone cannot establish an error.

**Check a fraction first.** [Nine large gaps in seven abstracts](percentages.md) include a category label, changes of denominator and a count we can cross-check in two tables. Run `just verify-numbers` to check the arithmetic with Git alone.

## Does a citation cutoff change the queue?

Yes. On [the reference run](results.json) **25 of 1,492** papers with a signal had 100 or more distinct citing PMIDs. Restricting review to those 25 would set aside the other 1,467. The label is automatic. We have no independent verdicts on error rates.

| Citing records | Screened papers | With a parseable pair | With a signal | Papers flagged per 100 checkable¹ |
| --- | ---: | ---: | ---: | ---: |
| Below 100 | 154,004 | 111,593 | 1,467 | 1.315 |
| At least 100 | 6,132 | 3,954 | 25 | 0.632 |
| All | 160,136 | 115,547 | 1,492 | 1.291 |

¹ Each paper counts once, even if several pairs trigger checks. The parser found 278,022 estimate–interval pairs. Of these, 88,236 had an adjacent p-value. The 1,674 pair-level flags comprise 979 outside the interval, 268 with reversed limits and 427 p-value checks.

**Different coverage matters.** The parser found a pair in 64.5% of the more cited papers versus 72.5% of the others. Among papers with a pair, [reweighting](flags_standardized.sql) the less cited group to match the 42 shared strata of the more cited group lowered its rate from 1.315% to 1.179%. Strata combine five-year publication periods, one, two or at least three extracted pairs, and presence of an adjacent p-value.

This describes retrieval on PubMed `full-pubmed26n1767-e21942ab6af869c6`. It cannot tell us whether more cited papers have fewer statistical errors. A follow-up audit should sample papers both with and without signals, including those without a parseable pair. Reviewers would need the full contrast, interval definition, test and any correction. Keep unresolved cases separate.

## Run the queries

With [small local databases](../../data/marts/), use `just study-sql research/statistical-checks/interval_counts.sql`. The [query list](queries-v1.json) selects the full screen for population estimates, detailed intervals for the scale check, and text for the 100+ citation searches. The correction search also opens the notice records.

With the reference databases installed, run `uv run --locked python data/pubmed/summary_tables.py "$PUBMED_ROOT" --check`. Add `--reparse` to compare every saved pair with a fresh extraction. For other inputs, follow the [PubMed guide](../../data/pubmed/) to prepare a native database and set `PUBMED_ROOT`. From the repository root, use the demo or a full snapshot.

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
