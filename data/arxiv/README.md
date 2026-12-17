# arXiv metadata

For paper bodies, see [Find and read arXiv papers](markdown.md). That optional collection has 1,730,536 extractions. A separate citation index ranks the papers with recorded references to their arXiv versions.

The [reference catalog](release-316.json) has **3,294,281 distinct papers**, with abstracts for all and a DOI field on 1,352,416. It uses [Cornell's Kaggle release 316](https://www.kaggle.com/datasets/Cornell-University/arxiv/versions/316), dated December 12, 2026. The latest first submission in it is December 10. See [arXiv's bulk access options](https://info.arxiv.org/help/bulk_data/index.html).

| Item | Bytes |
| --- | ---: |
| Original metadata ZIP | 1,921,797,527 |
| JSON inside the ZIP, read as a stream | 5,799,438,572 |
| Nine Parquet files | 1,308,672,528 |
| ZIP, Parquet and manifest retained together | 3,230,471,945 |

Only the code, reference manifest and invented tests belong in Git. There are no PDFs or paper source bundles here. Read the publisher record and check the specific version and its license when using an article. A preprint and its journal publication may describe the same work.

## Build a local catalog

On Linux from the repository root, use a private directory. The first script downloads the whole pinned archive. It resumes a partial transfer and checks the provider's expected length, MD5 and ZIP directory. The conversion reads every record once. It never writes the full JSON to disk.

```bash
set -eu
umask 077
uv sync --locked
export PATH="$PWD/.venv/bin:$PATH"
A=.local/arxiv
python data/arxiv/arxiv_source.py "$A"
python data/arxiv/arxiv_catalog.py "$A"
python data/arxiv/arxiv_catalog.py "$A" --check
```

The converter writes to a new directory and checks the row count, IDs and titles with DuckDB before making the directory visible. `--check` compares stored file digests and recounts the local catalog. To compare the output byte for byte with this run use `cmp data/arxiv/release-316.json "$A/catalog-316/manifest.json"`. Compression library versions can change file digests. Keep old releases separate from new ones.

## Query

```bash
uv run --locked python - <<'PY'
import duckdb
db = duckdb.connect(config={"threads": 2, "memory_limit": "2GiB", "temp_directory": ""})
db.read_parquet(".local/arxiv/catalog-316/*.parquet").create_view("papers")
print(db.sql("""
    SELECT arxiv_id, submitted, title FROM papers
    WHERE list_contains(categories, 'cs.LO')
      AND contains(lower(title), 'prolog')
    ORDER BY submitted DESC, arxiv_id LIMIT 5
""").fetchall())
PY
```

Each paper appears once, in a file chosen by the broad prefix of its first category. The `other` file includes many specialized physics categories. Search the complete `categories` list across files to include cross-listings. `submitted` is the first version's date, `updated` is the metadata update date and `version` is the last version in the snapshot. The text is the snapshot's current text with whitespace normalized. Filtering by `submitted` alone can leak later revisions into a historical evaluation.

## Optional private storage

`python data/arxiv/arxiv_r2.py .local/arxiv` validates local files and reports size without any cloud request. To keep the ZIP and Parquet privately, configure the [same four R2 environment variables as PubMed](../pubmed/#optional-r2-storage). Storage and requests can incur charges.

```bash
uv run --locked python data/arxiv/arxiv_r2.py .local/arxiv --publish
uv run --locked python data/arxiv/arxiv_r2.py .local/arxiv --verify
```

The remote prefix is `arxiv/v1/kaggle-316/`. Publication checks expiry rules, creates missing objects conditionally and verifies length, single-part ETag and SHA-256 metadata. It writes `manifest.json` last and reads it back. A reader should only open files named by that manifest. Verification never uploads. Keep credentials out of notebooks, command arguments and Git.

### Restore the catalog on another machine

With R2 access and the pinned release already published, skip the ZIP and conversion. From the repository root, fetch the nine searchable files once (1.31 GB), then run queries locally.

```bash
umask 077
uv run --locked python data/arxiv/arxiv_r2.py .local/arxiv --restore-catalog
python3 frontier init
uv run --locked python frontier search arxiv "value of information" --titles
```

The remote manifest must match [the pinned copy](release-316.json) byte for byte. Completed files survive an interrupted transfer under `.catalog-316.incomplete/`. Repeat the command to reuse files that pass their size and SHA-256 checks. A conflicting file stops the restore. The final catalog appears after DuckDB verifies counts and unique IDs. An existing complete catalog is verified locally without downloading it again.

## Look for related PubMed records

A preprint can point to a journal publication also indexed in PubMed. The [join](bridge.sql) lowercases and trims the DOI fields, keeps single DOI-shaped values and matches them exactly. It does no title matching. The output is a list of candidates for review.

The [full comparison](bridge-316.json) used 41,559,710 PubMed records and release 316 of the arXiv metadata. It found 184,441 shared DOI strings. Of those, 184,123 linked one record on each side, 302 linked multiple preprints and 16 linked multiple PubMed records. This gives 184,775 possible record pairs. A one-to-one match does not establish that the papers use independent data. Two preprints, [1708.09427](https://arxiv.org/abs/1708.09427) and [1711.05775](https://arxiv.org/abs/1711.05775), both point to [one journal article](https://pubmed.ncbi.nlm.nih.gov/31467326/).

The [title comparison](review.md) found 385 pairs with enough words to compare but no longer word in common. Even the one-to-one matches include unrelated titles. Keep links, versions and publication status available for review.

With a [full PubMed file](../pubmed/) and the catalog available on the same machine, run from the repository root. The query uses a read-only connection and temporary tables, with disk spill disabled. Omit `--check` on other snapshots. The optional `--pairs` creates a new private file containing identifiers and source versions. Omit `--titles` to skip reading article titles.

```bash
uv run --locked python data/arxiv/bridge.py "$PUBMED_ROOT/native/full.duckdb" \
  .local/arxiv/catalog-316 --check --titles --pairs .local/publication-links.parquet
python3 frontier init
uv run --locked python frontier matches pmid:31467326
```
