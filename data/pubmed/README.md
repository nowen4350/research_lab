# PubMed warehouse

Use the same SQL against local Parquet files or a native DuckDB copy. Optional Cloudflare R2 storage lets you keep versioned inputs and snapshots outside the machine doing the analysis.

To rerun the saved studies, start with [small versioned DuckDB inputs](../marts/). `just verify-queries` checks all 17 PubMed queries using five private versions from a single snapshot. Use the full native files below to rebuild them or change the population.

The source for real imports is the U.S. National Library of Medicine (NLM). See the [PubMed download page](https://pubmed.ncbi.nlm.nih.gov/download/) and [baseline README](https://ftp.ncbi.nlm.nih.gov/pubmed/baseline/README.txt). A local snapshot can lag the live index. No NLM data or credentials are distributed here.

## Run a complete example offline

From the repository root, install the locked dependencies with uv on Linux using Python 3.12–3.14. Then create a new directory for the demo. Paths with spaces are supported.

```bash
uv sync --locked
export PUBMED_ROOT="$PWD/.local/demo"
(cd data/pubmed && uv run --locked python -m warehouse.demo --root "$PUBMED_ROOT")
data/pubmed/sql 'SELECT pmid, title FROM articles ORDER BY pmid'
data/pubmed/sql < research/statistical-checks/interval_counts.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/timeline.sql
```

The [demo](warehouse/demo.py) generates six invented XML events across a baseline and an update. A replacement and a deletion leave three current articles. Two match the observational study screen. One reported p-value is deliberately inconsistent with its interval. The example also contains a mismatched percentage. All identifiers are synthetic.

The demo refuses to replace an existing directory. Omit `--root` for a fresh temporary run, or reuse the saved database with `data/pubmed/sql`. Select a separate directory for real data.

## Fetch an NLM sample

The following commands contact NLM and write to disk. The sample includes five compressed source files when a full sequence is available. It exercises the import and update logic. It is unsuitable for estimating population rates. The fetcher checks for at least 5 GiB free before downloading a file. A full corpus needs considerably more space for raw XML, intermediates, Parquet, and the native database.

```bash
export PUBMED_ROOT="$PWD/.local/pubmed"
(
  set -e
  cd data/pubmed
  uv run --locked python -m warehouse --root "$PUBMED_ROOT" --sample fetch
  uv run --locked python -m warehouse --root "$PUBMED_ROOT" --sample build --workers 1
  uv run --locked python -m warehouse --root "$PUBMED_ROOT" --sample verify
  uv run --locked python -m warehouse --root "$PUBMED_ROOT" --sample sync --offline
  uv run --locked python -m warehouse --root "$PUBMED_ROOT" --sample derive
  uv run --locked python -m warehouse --root "$PUBMED_ROOT" --sample verify --native
)
data/pubmed/sql --sample 'SELECT year, count(*) FROM articles GROUP BY year ORDER BY year DESC'
```

For a full import, choose a fresh root on a volume with enough space and omit `--sample` throughout. For a full local snapshot with `derive` complete, create the [topic database](../../research/cholangiocarcinoma/) once with the following command. It preserves an existing topic file.

```bash
(cd data/pubmed && uv run --locked python -m warehouse.literature "$PUBMED_ROOT")
```

**Check the published counts.** With both full native databases installed, run `uv run --locked python data/pubmed/summary_tables.py "$PUBMED_ROOT" --check`. The [eight tables](summary_tables.py) cover the [topic study](../../research/cholangiocarcinoma/) and [statistical screen](../../research/statistical-checks/). The check opens the two files read-only, requires the same snapshot, then compares 41 aggregate rows with the reference. It includes a digest of the paper-level inputs to the screen counts so two different cohorts cannot pass merely by having the same totals. Add `--reparse` to extract the intervals again and compare every pair, including duplicates. Omit `--check` to inspect aggregate JSON for another complete snapshot. The small demo and five-file sample cannot reproduce these populations.

The launcher reads the native file by default, without external access or disk spill. Use `--parquet` to query the retained files through the manifest, `--cca` for the topic database, and `--memory-gib N` to set a query's DuckDB memory limit. The default is 12 GiB per connection. Arrow and Python need additional memory. The launcher accepts SQL as one argument or on standard input. Use only trusted SQL and trusted local files.

## Data flow

| Step | Output and checks |
| --- | --- |
| [Fetch](warehouse/acquire.py) | Ordered NLM file list, compressed XML and checksums. A completed file is reused after verification. |
| [Parse](warehouse/records.py) and [stage](warehouse/stage.py) | Typed Arrow batches and a cached Parquet file per source. The cache key includes file identity, checksum, parser code and PyArrow version. |
| [Build](warehouse/snapshot.py) | Immutable parts, a manifest and a DuckDB catalog. Revisions replace earlier records and a deletion removes the PMID from live views. |
| [Sync](warehouse/native.py) | A local DuckDB database containing the current articles, nested data and study screen. Local inputs take priority. Missing parts can be streamed from R2 unless `--offline` is set. |
| [Derive](warehouse/intervals.py) | Cached estimate and interval pairs. The cache tracks the snapshot and the extraction recipe. |
| [Literature slice](warehouse/literature.sql) | Topic records and aggregate method counts, including abstracts outside the observational screen. |

The warehouse keeps `articles`, `abstracts`, `authors`, `affiliations`, `mesh`, `citations`, and `publication_types`. Use the native file for repeated text searches and for `studies` and `reported_intervals` together. The topic file has its own `articles`, `methods`, and `snapshot` tables. Record the snapshot ID alongside results. A change of annual baseline or parser requires a fresh root.

## Optional R2 storage

The offline example and local import need no account. For cloud operations use a bucket you control, supply `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, and `R2_BUCKET` in the process environment, and make DuckDB's `httpfs` extension available. Keep private settings outside the repository. Remote operations can incur storage and request charges.

Run `uv run --locked python -m warehouse --help` from `data/pubmed` to inspect commands. Explicitly choose your scope. Commands without `--sample` use the full scope.

| Operation | Behavior |
| --- | --- |
| `--root DIR publish` | Uploads the raw and compacted files, checks the remote result and writes a manifest last. Synthetic demo snapshots are blocked. |
| `status`, `verify`, `query` without a root | Read R2. Use `--snapshot ID` to pin a version. Text scans can transfer large amounts of data. |
| `--root DIR sync` | Reuses existing local parts and reads missing ones from R2 to build the native database. |
| `catalog` and `screen` | Write a view-only catalog or a derived study screen and catalog. The cloud build uses Linux shared memory. |
| `refresh` | **Writes to R2**, including when a local root is supplied. With no root, it stages new source groups in shared memory. Use separate `fetch` and `build` commands for a local-only workflow. |
| `query --scratch --days 7` | Saves a bounded result to R2. The matching bucket expiration rule must already exist. |

Durable objects live under `pubmed/v1/`. Scratch requires an enabled expiration rule on `1d/`, `7d/`, or `30d/` with the matching number of days. The default is one day. Each result is limited to 64 MiB of compressed Parquet. The storage layer checks a 150 GB PubMed inventory cap before uploads. That cap is a guard in this program, separate from provider billing.

The [tests](tests/) exercise the import, revision handling, cache reuse, local queries, remote storage interfaces and SQL examples using temporary files and mocked cloud operations.
