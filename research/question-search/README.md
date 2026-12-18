# Which detail is worth a reading slot?

A literature search can start with what the reader saw, what they need to know, or a fact they could look up. We compare those options on case summaries with independent judgments of article relevance.

## Motivation

In a [retrospective case search](../../frontier/graphs/evidence.context.json) the reader wanted to know whether two findings shared an origin. An imaging query missed [Raphael et al.](https://pubmed.ncbi.nlm.nih.gov/24261372/). A query about the assumption found it fourth in six results. We knew the outcome. We therefore tried a simpler rule on other cases, using only the type of question the benchmark provided. That rule reorders results and does not infer a clinical hypothesis.

```bash
python -m papers search '"liver mass" vertebr*' --source pubmed --scope abstract --before 2022
python -m papers search '"bone lesion*" "known malignancy" biops*' --source pubmed --scope abstract --before 2022
```

## What the comparison can establish

The [protocol](protocol.md) fixes the question, candidate universe, ranking rules and comparisons. We used short summaries and relevance assessments from the NIST [2014](https://trec.nist.gov/data/clinical2014.html) and [2015](https://trec.nist.gov/data/clinical2015.html) Clinical Decision Support tracks. Search sees the input summaries, type and an optional extra field. The scorer separately opens the relevance judgments. An earlier exploratory [precision medicine study](../evidence-frontier/) ranked already judged records. Here all eligible local matches compete, including ungraded papers.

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
```

The [commitment](commitment.json) contains input hashes, software versions, counts and the SHA-256 of the private file. Inspect differences as a separate run if a source or environment changes. Keep individual predictions, exclusions and labels private. For a new study, commit the protocol and ranking digest before scoring.
