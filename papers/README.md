# Search local papers

Use the browser to read papers side by side with the results. Use the same search from a terminal or an agent. The search service reads local snapshots. Its only optional connections are fixed commands configured by the operator, for example a worker on a second machine in the lab.

## Try an installed library

Run these examples from the repository root with the [locked environment](../pyproject.toml) active.

```bash
python -m papers info
python -m papers search '"rare disease*" "knowledge graph*"'
python -m papers --json search 'cholangiocarcinoma "circulating tumor DNA"' --scope abstract
python -m papers show pmid:41684391
python -m papers overlap pmid:41684391 pmid:41632668
python -m papers search '"value of information"' --scope body --limit 5
python -m papers passage arxiv:1207.1394 --phrase 'value of information'
python -m papers serve
```

Open the printed loopback address. Select a paper to read the abstract and follow its recorded references. Use **+** on two or more PubMed rows, then **Compare**, to see which sources they cite together. You can also compare all PubMed records on the page. The browser keeps manual selections on the device. Use the address bar to return to a search, selected record or phrase in a paper. Press `/` to focus the query and `j` or `k` to move through results. Source links open external sites.

One [worked example](../research/value-of-information/#experiment-3--can-missing-data-change-the-next-question) starts from a passage about how a simulator answers questions. A small synthetic model then tests when that assumption changes the value of looking up another record.

The default is **titles**. Unquoted words are all required. Double quotes group adjacent words and a trailing `*` matches the start of the final word. For instance, `"rare disease*"` includes *rare diseases*. SQLite tokenizes on punctuation, folds case and handles common Latin accents. Operators such as `OR` are search words. Titles and abstracts can each supply some of the required terms. Each quoted phrase must occur within one field.

| Option | Meaning |
| --- | --- |
| `--source pubmed` or `--source arxiv` | Search one index. With both installed, metadata searches combine them by default. |
| `--scope abstract` | Include the abstracts. A title-only record can still match. |
| `--scope body` | Search installed arXiv Markdown, including bibliographies. Each term is a literal case-insensitive substring. Quote phrases and omit `*`. |
| `--available` | Keep arXiv records with a nonempty body in the reading index. |
| `--order cited` | Use only arXiv papers with a reported Crossref preprint count. A missing count is unknown. |
| `--after 2019 --before 2024` | Include both endpoint years. PubMed uses the issue year when supplied. arXiv uses first submission. |
| `--order oldest` | Reverse the default year order. Undated records appear last. |
| `--limit 10 --offset 20` | Return the third page. Limit is 1–100. Refine the search beyond offset 1,000. Totals and year counts cover all matching records. |

Run `python -m papers --json search …` for the normalized query, terms, snapshots, counts by source and year, and stable paper IDs. Resolve a list of up to 500 IDs from one collection with `cards`. Use `show` to read the abstract, subject terms, authors and identifiers. The PubMed author display is limited to the first ten. Use `passage --start N` to continue a Markdown page or repeat a phrase search at the returned `next` offset.

## What a result means

- A hit identifies a record. Check the claim against its source. Follow the [research notebook](../frontier/#look-up-evidence) to record the specific claim, its population and the observation that would change your mind.
- PubMed discovery suppresses records tagged as a retracted publication, retraction notice, expression of concern or published erratum. Direct lookups include warnings. The local snapshot may lag a new correction.
- Only recorded outgoing PubMed identifiers are available. `overlap` compares 2–20 PMIDs, removes repeated IDs within each list and reports the number shared by at least two papers. It shows up to 100 shared sources with the citing IDs. An empty list is inconclusive. Shared references alone cannot tell you whether two reports used the same participants.
- To [save a directed citation graph](../frontier/#connect-papers), pipe `--json overlap` or `--json show` into `python3 frontier cite QUESTION`. Record your own interpretation with `frontier relate`.
- Supplied DOI links suggest related preprint and journal records. Keep them separate until verified. Preprints, reports and independent studies are different counting units.
- PubMed here holds records and abstracts. The [arXiv body collection](../data/arxiv/markdown.md) is a subject subset. Extraction can lose text or mathematical formatting. The first body query scans compressed data and may take minutes. The mirror caches matching IDs for reuse across pages, date filters and sort orders.

## Try a small offline library

Install dependencies with `uv sync --locked` and use `source .venv/bin/activate`. This demo uses the existing [invented PubMed records](../data/pubmed/warehouse/demo.py) and new paths under the ignored `.local/` directory. It leaves an installed configuration untouched.

```bash
mkdir -p .local
demo=$(mktemp -d .local/paper-demo.XXXXXXXX)
(cd data/pubmed && python -m warehouse.demo --root "../../$demo/input")
python -m papers.index pubmed "$demo/input/native/full.duckdb" "$demo/index" --batch 2
printf '{"pubmed":{"database":"%s/input/native/full.duckdb","index":"%s/index"}}\n' \
  "$demo" "$demo" > "$demo/config.json"
python -m papers --config "$demo/config.json" search synthetic
python -m papers --config "$demo/config.json" overlap pmid:3 pmid:4
```

The search returns three records. Both selected papers cite the same invented record, `pmid:1`.

## Prepare a private installation

Use a complete [native PubMed warehouse](../data/pubmed/) and/or an [arXiv reading index](../data/arxiv/markdown.md). Each input must be an immutable local snapshot. Build one index beside each installation. Use a new output directory for a changed snapshot.

```bash
python -m papers.index pubmed "$PUBMED_ROOT/native/full.duckdb" .local/papers/pubmed
python -m papers.index arxiv .local/arxiv/reading.duckdb .local/papers/arxiv
```

The builder uses SQLite FTS5 for word positions and a compact table for titles, IDs, dates and result metadata. DuckDB provides original records and references. The index contains no second copy of the abstract strings. Keep it private because word positions and titles still reveal content. It consumes additional disk space. The default batch holds 400,000 records in memory. Reduce `--batch` on a smaller machine. Start with one worker and use `--workers` for parallel PubMed batches when memory permits.

Each part has a snapshot identifier, row range, row counts and an FTS integrity check. The builder publishes a manifest only after all parts finish. An interrupted build can be rerun with the same arguments. Keep the warehouse and Parquet files unchanged. For a new release rebuild into new paths, update the configuration and restart the reader to clear cached results.

Create `.local/papers.json` with the installed sources. These example paths are relative to the repository root. The `links` entry is optional and uses the [local DOI pairs](../data/arxiv/#look-for-related-pubmed-records).

```json
{
  "pubmed": {"database": ".local/pubmed/native/full.duckdb", "index": ".local/papers/pubmed"},
  "arxiv": {"database": ".local/arxiv/reading.duckdb", "index": ".local/papers/arxiv"},
  "links": ".local/publication-links.parquet"
}
```

When the complete compressed Markdown mirror is on the same machine, add this optional block to the configuration. The reader explicitly uses offline mode.

```json
{
  "texts": {
    "folder": ".local/arxiv/markdown-64afbfa92b18",
    "search": ["python", "data/arxiv/text_search.py"],
    "read": ["python", "data/arxiv/text_reader.py", "--offline", "--cache"]
  }
}
```

For a warehouse on another lab machine, use an operator-controlled command in place of that source's database and index paths. The worker reads one JSON request from standard input and returns one JSON response. No query text is interpolated into the command. For example, run the same checkout on the storage machine and use a private SSH host alias.

```json
{
  "pubmed": {
    "command": ["ssh", "-T", "-o", "BatchMode=yes", "library-host",
      "cd research_lab && .venv/bin/python -m papers.worker pubmed .local/papers/pubmed .local/pubmed/native/full.duckdb"]
  }
}
```

The optional text adapters can likewise wrap a local mirror on another host. The search adapter must return a verified ID Parquet file under the local `matches/` directory. The reader must return a verified local `cache/` file for one paper. There is no automatic cloud fallback.

The browser binds only to `127.0.0.1`. It has no user authentication. Keep it private. A trusted same-origin proxy can use `--base /apps/papers/ --origin https://library.example.org`. The server uses a bounded in-memory queue and a separate worker for scans. Its cache keeps up to 80 recent requests in memory. Searches can appear in browser history. Keep patient identifiers and confidential notes out of queries.
