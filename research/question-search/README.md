# Which detail is worth a reading slot?

**Does knowing the question help?** On 60 case summaries, giving a small boost to terms about diagnosis, testing or treatment found a definitely relevant paper in the first five for **32 cases**. The summary alone found one for **29**. On [30 new ICU summaries](transfer.md), the same rule found a match for **11 vs 9**. Missing judgments could reverse both leads.

[Protocol](protocol.md) · [Frozen rankings digest](commitment.json) · [Aggregate results](results.json) · [Plan a review](review.md) · [Reproduce](#reproduce)

Run `python3 research/question-search/review.py` to explore the nine unknowns without any data files. A [second planner](transfer-review.md) uses the first grades to update the order of 27 reviews. With the private inputs and rankings already installed, `just verify-search` verifies both studies and review models offline. It does not open the warehouse.

## What worked

Each number in the middle columns counts cases with at least one paper that NIST assessors rated definitely relevant. The last column counts individual results with any judgment.

| How to choose papers | First read, out of 60 | Five reads, out of 60 | Judged slots, out of 300 |
| --- | ---: | ---: | ---: |
| Summary alone | 12 | 29 | 279 |
| Boost terms for the actual question | 15 | 32 | 285 |
| Boost terms for a different question | 13 | 28 | 283 |
| Boost papers cited by other candidates | 11 | 29 | 279 |

The question rule changed the set of five in 38 cases. It gained three known successes and lost none. Both methods succeeded in 29 and neither had a known success in 28. The rule met the [criterion for another test](protocol.md#outcomes-and-decision-rule). It gained one case in 2014 (17 vs 16) and two in 2015 (15 vs 13). Gains came from diagnosis (12 vs 10) and treatment (11 vs 10). Testing tied at nine. Each question category had 20 cases.

**Missing judgments can reverse the result.** Of 24 unjudged case and paper pairs across the two sets of five, only nine across seven cases can change the difference. Counting shared papers consistently, the question rule could finish anywhere from **three cases behind to four ahead**. This range describes uncertainty about missing grades. Even a completed set of grades would leave uncertainty about new cases.

An [exploratory calculation](review.md) finds that four reviews can settle whether the question rule finishes ahead. The hardest case needs all nine.

When we skip unjudged papers and take the first five judged results from each list of 100, all 60 cases qualify and the counts stay at 32 and 29. A real search cannot know in advance which papers to skip. Accepting either positive grade at the original budget yields 39 vs 35.

## What is a working diagnosis worth?

For 20 questions the benchmark also supplied a working diagnosis. Searching the summary alone and reading five found a definite match for 10. Adding that field at the price of one read gained one case and lost none. The two unjudged slots could add up to two successes. With time for only two reads, the gain disappeared.

| Attention spent on lookup | Abstracts left | Known successes out of 20 | Possible change vs five summary reads |
| ---: | ---: | ---: | ---: |
| 0 | 5 | 11 | +1 to +3 |
| 1 | 4 | 11 | +1 to +3 |
| 2 | 3 | 11 | +1 to +3 |
| 3 | 2 | 8 | −2 |
| 4 | 1 | 7 | −3 |

This comparison prices access to an existing field in units of reviewer attention. We did not measure actual time, the cost of diagnosis or any effect on care.

## Where the search failed

Every case had a known definite match in our index. For **13 cases**, the first 100 summary results contained none. Reordering those same candidates cannot recover a known hit. For **15 more**, a known match was in the 100 but outside the question rule's first five. Try expanding the candidate set and improving the order as separate experiments on fresh cases.

We indexed 674,392 of 733,328 eligible IDs. Our PubMed snapshot lacked 57,377 and the [exclusion rules](protocol.md#design-fixed-before-scoring) removed another 1,559. There were 49,064 title-only and 33 abstract-only records. Of 75,756 judged pairs, 3,694 were definite matches. Our index contained 3,631 of these and the summary search surfaced 319 in its top 100 per case. Only 3,421 of the 6,000 slots had judgments.

## Motivation

In a [retrospective case search](../../frontier/graphs/evidence.context.json) the reader wanted to know whether two findings shared an origin. An imaging query missed [Raphael et al.](https://pubmed.ncbi.nlm.nih.gov/24261372/). A query about the assumption found it fourth in six results. We knew the outcome. We therefore tried a simpler rule on other cases, using only the type of question the benchmark provided. That rule reorders results and does not infer a clinical hypothesis.

```bash
python -m papers search '"liver mass" vertebr*' --source pubmed --scope abstract --before 2022
python -m papers search '"bone lesion*" "known malignancy" biops*' --source pubmed --scope abstract --before 2022
```

## What the comparison can establish

The [protocol](protocol.md) fixes the question, candidate universe, ranking rules and comparisons. We used short summaries and relevance assessments from the NIST [2014](https://trec.nist.gov/data/clinical2014.html) and [2015](https://trec.nist.gov/data/clinical2015.html) Clinical Decision Support tracks. Search sees the input summaries, type and an optional extra field. The scorer separately opens the relevance judgments. An earlier exploratory [precision medicine study](../evidence-frontier/) ranked already judged records. Here all eligible local matches compete, including ungraded papers.

We committed the [protocol](https://github.com/nowen4350/research_lab/commit/701cd9d) and then the [ranking code, comparison and digest](https://github.com/nowen4350/research_lab/commit/1a174cda6037fa2757eb3f5d2fe3537bdb7363be) before downloading the judgments for local scoring. Both runs produced the same 260 lists. The second run also recorded excluded IDs privately to measure coverage. No ranking rule changed. The assessment files are public. [The scorer](score.py) checks both source hashes and the prediction digest.

A successful search retrieves at least one article the assessors judged definitely relevant. The [track overview](https://trec.nist.gov/pubs/trec24/papers/Overview-CL.pdf) describes pooled judgments of full articles. We rank modern PubMed titles and abstracts. A missing judgment stays unknown. Article relevance alone cannot tell us whether a reader made a better decision.

## Reproduce

Use the [native PubMed database](../../data/pubmed/) and the locked Python environment. Start in the repository root. The NIST inputs require `curl` on first use. Place them in private storage. The index lives in RAM and closes after the search. The source database opens read-only.

```bash
set -eu
umask 077
uv sync --locked
export PATH="$PWD/.venv/bin:$PATH"
STUDY=research/question-search
mkdir -p .local
RUN="$(mktemp -d .local/question-search-XXXXXXXX)"
python "$STUDY/materials.py" "$RUN/inputs"
python "$STUDY/rank.py" "$PUBMED_ROOT/native/full.duckdb" "$RUN/inputs" > "$RUN/predictions.json"
python "$STUDY/commitment.py" "$RUN/inputs" "$RUN/predictions.json" > "$RUN/commitment.json"
cmp "$RUN/commitment.json" "$STUDY/commitment.json"
python "$STUDY/score.py" "$RUN/inputs" "$RUN/predictions.json" "$RUN/grades" \
  --fetch --check --queue "$RUN/review.json"
```

The [commitment](commitment.json) contains input hashes, software versions, counts and the SHA-256 of the private file. Inspect differences as a separate run if a source or environment changes. Keep individual predictions, exclusions and labels private. For a new study, commit the protocol and ranking digest before scoring.

Continue to the [30-case test](transfer.md#reproduce). Once both runs are present, `just verify-search "$RUN"` checks both sets of scores and the review model offline.

Omit `--fetch` to run from the cached files. Omit `--check` to print aggregates. The optional `--queue` writes the nine pairs to a new private file. It omits methods, ranks, grades and narrative text. Omit that flag when repeating a check. The reference search took about 4½ minutes and peaked at 6.2 GiB resident memory, including the in-memory index.
