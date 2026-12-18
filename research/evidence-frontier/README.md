# Evidence frontier

Which use of a reviewer's next minute is most likely to change what they can conclude? Three options are to recover missing context, follow a related paper, or open the full report.

Try **D5** in the reader. Asked about cancers diagnosed between screening visits, the first hit described a *planned* analysis. Following [the trial](https://clinicaltrials.gov/study/NCT04838756) from the [interim paper](https://pubmed.ncbi.nlm.nih.gov/37541274/) to the [primary analysis](https://pubmed.ncbi.nlm.nih.gov/41620232/) changes what the reviewer can say. The first paper remains useful for a question about reading workload.

The studies here measure search relevance, reported outcomes, evidence location and illustrative decision values. None measures the benefit of a recommendation to an individual patient. The work uses public research records and aggregate estimates. No patient records are needed.

## Findings from the reference run

For a separate comparison that searches beyond the judged pool, see [which detail is worth a reading slot](../question-search/). The two studies use different tasks and denominators.

| Task | Finding | What the score means |
| --- | --- | --- |
| Mask a field in 40 molecular case descriptions | With five units of time, buying the missing field for one unit then reading found 28 matches. Spending all five on disease-only search found 11. | Top-grade NIST match, assuming a complete field was available. |
| Give the whole query up front | Lexical, Bayesian and graph-assisted methods each found 30 matches in five reads. | Relevance in a judged pool, which can include animal evidence. |
| Find a report linked to a trial | Of 160 registrations, 66 had a match in the first five hits. Citation expansion raised this to 77, then context scoring to 84. | The registry references the paper and the paper names the trial. |
| Allocate 303 full-text checks | Outcome words with the least abstract overlap identified 267 questions whose accepted evidence all lay beyond the abstract. Random selection would average 149.25. | Evidence location for a specific question. The rule still missed 331 of 598 such questions. |
| Predict an unseen study | The common-effect prediction missed the community study. Allowing population differences made much wider predictions. | Prediction of a reported gastric cancer hazard ratio, conditional on its standard error. |
| Project reporting activity | Holding the rate constant beat a linear extrapolation at 5, 10, 15 and 20 years. The aggregate errors were 28%, 47%, 68% and 92%. | Reports tagged as randomized studies per million PubMed titles in three broad searches. |

[Reference numbers](results.json) · [Frozen NIST protocol](protocol.md) · [Exploratory tests](additional-tests.md) · [Model and source notes](methods.md) · [Decision framework](../../concepts/evidence-selection.md)

## Quick start

**With existing inputs**, run `just verify-evidence .local/evidence-frontier` from the repository root, substituting your study folder. This checks all 23 sections offline. Verification links the 13 inputs into a temporary directory and leaves existing reports and rankings intact. It fails if an input is missing.

From this directory the following commands require only Python 3.12–3.14 and the six printed estimates in [effects.csv](effects.csv). The second command writes prediction results into a new temporary directory.

```bash
python3 decision.py
python3 borrowing.py "$(mktemp -d)"
```

To run the offline checks from the repository root, use `uv sync --locked` and `uv run --locked python -m pytest -q research/evidence-frontier`.

## Build the full study

Use a full native [PubMed warehouse](../../data/pubmed/). The small synthetic and five-file examples lack the study populations. The following run assumes `PUBMED_ROOT` identifies an existing warehouse. Start at the repository root on Linux. Use a **new private output directory** for each new snapshot. Initial preparation uses the [ClinicalTrials.gov API](https://clinicaltrials.gov/data-api/api), NIST and Evidence Inference. The extracts open DuckDB read-only with external access and temporary spill disabled. The data pipeline does not require any LLM or cloud credentials.

```bash
set -eu
umask 077
uv sync --locked
export PATH="$PWD/.venv/bin:$PATH"
DB="$PUBMED_ROOT/native/full.duckdb"
test -f "$DB"
mkdir -p .local
OUT="$(mktemp -d "$PWD/.local/frontier-XXXXXXXX")"
echo "$OUT"
cd research/evidence-frontier
mkdir "$OUT/registry"

python registry.py "$OUT/registry/snapshot.json"
python trec_source.py "$OUT/trec"
python full_text.py "$OUT/ei" --prepare

python extract.py "$DB" > "$OUT/cohort.jsonl.gz"
python corpus.py "$OUT"
python extract.py "$DB" --ids "$OUT/requested.json" > "$OUT/neighbors.jsonl.gz"
python extract.py "$DB" --ids "$OUT/trec/pmids.json" > "$OUT/trec/judged.jsonl.gz"
python extract.py "$DB" --pmc "$OUT/ei/pmcs.json" > "$OUT/ei/sources.jsonl.gz"
python link_check.py "$DB" "$OUT/registry/snapshot.json" > "$OUT/registry/mentions.json"
python analyze.py "$OUT"
```

Open `$OUT/artifacts/index.html` locally. The reader embeds the comparisons and uses ordinary links to articles. `$OUT/summary.json` holds the aggregate results. Keep raw downloads, study texts, full rankings and generation logs private and out of Git.

For another run on the same inputs use `python analyze.py "$OUT" --check`. This rebuilds from cached inputs, verifies the NIST and Evidence Inference file hashes and compares against [the reference run](results.json). The reference used PubMed 2026 baseline and updates through file 1767, DuckDB 2.0.1 and the ClinicalTrials.gov release stamped 2026-12-16T10:00:05. A new registry download can change the benchmark, even with the same PubMed file. Omit `--check` for a new analysis. Review the trial watchlist and all accompanying interpretations before distributing a refreshed reader.

The numerical summary includes derived counts, public identifiers and links. It excludes article and benchmark texts. PubMed is provided by the U.S. National Library of Medicine. A cached snapshot can differ from the current index. See the [NLM data terms](https://www.nlm.nih.gov/databases/download/terms_and_conditions.html).
