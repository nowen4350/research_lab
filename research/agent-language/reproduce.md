# Reproduce the search and citation checks

## Offline examples and tests

Run these from the repository root. The [search](biliary.plan) and [overlap calculation](overlap.plan) use two small English grammars. Each accepts one sentence per line. No model, database or network is needed for these examples.

```bash
python3 research/agent-language compile research/agent-language/biliary.plan
python3 research/agent-language demo --claim 'In biliary, paper 201 cited both 11 and 12 in 2022.'
python3 research/agent-language count research/agent-language/overlap.plan
```

After installing the locked environment with `uv sync --locked`, run `uv run --locked python -m pytest -q research/agent-language`. Tests exercise synthetic records, a temporary DuckDB warehouse and simulated provider responses. They compare the fast ranker with a full sort on 30 generated graphs and check the population bounds against exhaustive enumeration.

## Check existing inputs

Run `just verify-agents` for the six study searches and both recorded Crossref checks at the paths below. It compares the original forecasts and observations in temporary storage and leaves the run directories alone. Use `just verify-agents "$RUN" "$CACHE"` with different paths.

From the repository root, use the saved cohort and the folder containing `forecasts.json`, `scope.json`, `scope-pairs.json`, `questions-2015.json` and both Crossref snapshots. Adjust the paths for your run. Neither command sends requests or replaces inputs.

```bash
CACHE=".local/evidence-frontier/cohort.jsonl.gz"
RUN=".local/agent-language/study"
python3 research/agent-language/direct.py "$RUN" "$CACHE" --check
python3 research/agent-language/allocation.py "$RUN" "$CACHE" --check
```

For only the six original searches, use `python3 research/agent-language study "$CACHE" --check`. To retain the new rankings, supply a fresh private output directory after `"$CACHE"`. The wider search needs the full native database.

## PubMed replay

Use a full [native warehouse](../../data/pubmed/). The script reads an existing database in place, with external access and temporary spill disabled. It uses the same [extract](../evidence-frontier/extract.py) as the evidence frontier study. If you already have that study's `cohort.jsonl.gz`, set `CACHE` to that file and skip the extraction command. You do not need its trial, neighbor or full-text downloads.

```bash
set -eu
umask 077
uv sync --locked
export PATH="$PWD/.venv/bin:$PATH"
DB="$PUBMED_ROOT/native/full.duckdb"
test -f "$DB"
mkdir -p .local
WORK="$(mktemp -d "$PWD/.local/language-XXXXXXXX")"
S=research/agent-language
CACHE="$WORK/cohort.jsonl.gz"
RUN="$WORK/study"
echo "$WORK"
python research/evidence-frontier/extract.py "$DB" > "$CACHE"
python "$S" run "$S/biliary.plan" "$CACHE" > "$WORK/biliary.json"
python "$S" study "$CACHE" "$RUN" --check
python "$S/wider.py" "$RUN" "$DB" --check
```

Use a fresh `RUN` directory name. Omit `--check` for a different snapshot. The [primary](results.json) and [wider](scope.json) summaries include snapshot identifiers and hashes of the outputs. The historical scores use exact ratios and deterministic PMID tie breaks. The sorted row prefixes keep at most `k` pairs per row for an unrestricted top `k`. For the greedy distinct-paper rule, before pick `k` at most `2(k−1)` earlier partners of any unused paper can be occupied. Keeping the best `2k−1` per row therefore suffices. Greedy selection can differ from the maximum-weight matching.

For the worked example on the reference snapshot, this command must return the same sentence in the `verified` field. It replays one search.

```bash
python "$S" run "$S/biliary.plan" "$CACHE" \
  --claim 'In biliary, paper 38994382 cited both 24767346 and 28472122 in 2022.'
```

## Optional Crossref lookups

These two `--fetch` commands send **public paper DOIs** to the [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/). They use sequential requests of up to 12 DOIs and require no API key. The first checks the 2020 pool for direct links. The second freezes the order of checks before querying papers outside the first pool. One check in that comparison means one source DOI, regardless of HTTP batching.

```bash
python "$S/direct.py" "$RUN" "$CACHE" --fetch > "$WORK/direct.json"
python "$S/allocation.py" "$RUN" "$CACHE" --fetch > "$WORK/allocation.json"
```

On interruption, retry the affected command. Successful batches can be reused on the same UTC day. If the corresponding `crossref.json` or `crossref-2015.json` already exists in `RUN`, remove `--fetch` from the command. The saved responses include identifiers, coverage flags and links among the specified DOIs. They exclude article texts.

With the original cached responses the following checks require no network.

```bash
python "$S/direct.py" "$RUN" "$CACHE" --check
python "$S/allocation.py" "$RUN" "$CACHE" --check
```

[Direct matches](direct.json) and [allocation results](allocation.json) include the retrieval date and a digest of the retained metadata. A later download can produce a different digest even if all counts agree. The checks require identical inputs. Do not interpret a failure on fresh data as a change in the science.

## What to inspect

- `forecasts.json` holds the candidate programs, pairs, counts and one path through a shared neighbor where available. `witnesses.json` has matching ordered lists of the first later observations as year and PMID, or `null`.
- `scope-pairs.json` repeats each selection with its topic result and the first wider matches before and after the cutoff. A selection can occur in several rankings. Deduplicate pairs before computing totals across lists.
- `questions-2015.json` records the two verification orders and candidate partners. The allocation script regenerates the orders and compares them before scoring.
- The reference run used DuckDB 2.0.1, PubMed baseline 2026 with updates through file 1767, snapshot `full-pubmed26n1767-e21942ab6af869c6`, and Crossref metadata retrieved on 2026-12-17. The [title screen](../evidence-frontier/cohort.sql) produced 59,290 distinct records across four topics before additional exclusions.

Keep the private extract, detailed rankings and local caches outside Git. PubMed is provided by the U.S. National Library of Medicine. Static extracts can differ from the current index. See the [NLM data terms](https://www.nlm.nih.gov/databases/download/terms_and_conditions.html).
