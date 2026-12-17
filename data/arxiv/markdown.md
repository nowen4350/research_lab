# Find and read arXiv papers

Search titles and abstracts on a local machine. For occasional reads, fetch one paper's row group from private object storage. For repeated [full-text searches](#search-the-markdown-offline), download the compressed Parquet files once and let DuckDB decompress batches in memory.

## What the collection covers

- The [Cornell metadata](README.md) has 3,294,281 unique identifiers. The catalog includes the text of the abstract and the submission date.
- The [arXiv Markdown collection](https://huggingface.co/datasets/ragarwal/arxiv-markdown) covers 58 categories through September 2026. Selection was by subject, with cross-listings. Its 869 Parquet files contain 1,730,536 papers in 29,727,416,547 bytes. Equations often survive as LaTeX. The provider reports OCR for about 12% of papers. Check equations, tables, figures and important claims against the source. Each paper keeps its own license.
- [Crossref arXiv Citations](https://huggingface.co/datasets/cometadata/crossref-arxiv-citations) counts distinct citing works in a July 2026 snapshot. It includes publisher and Crossref matches as well as references mined from metadata. We use the preprint identifier. Citations solely to the journal version can be missing. An unmatched paper gets a null count. Later papers have had little or no opportunity to accumulate citations.

A shared identifier does not guarantee that these snapshots describe the same revision. Check the [arXiv record](https://arxiv.org/) for the version and any withdrawal. Keep the collection private and check each paper's license before sharing text.

## How many of the most cited papers are available?

All 1,730,536 IDs matched the catalog. Each had nonempty text, though 424 had fewer than 100 words. The extracted text alone would occupy 108.78 GB as uncompressed UTF-8. The [coverage check](ranking-316.json) compares the subject collection with the full metadata catalog.

| Citing works per preprint | Catalog matches | With Markdown |
| --- | ---: | ---: |
| At least 1 | 1,042,010 | 549,756 |
| At least 2 | 566,445 | 288,548 |
| At least 10 | 102,453 | 43,437 |
| At least 100 | 4,549 | 2,675 |
| At least 1,000 | 193 | 172 |

An exact list of one million contains **526,592 papers with text** under our ordering. The last 433,555 places are drawn from 475,565 papers tied at one citing work each. Other choices among those ties would put the overlap anywhere from 507,746 to 549,756. `citation_rank` gives ties equal rank. `list_position` breaks ties reproducibly by the SHA-256 hash of the arXiv identifier, then by ID. Citation counts alone do not measure reliability or relevance.

## Prepare a reader

Start at the repository root on Linux with `uv sync --locked`. If the archives already exist in a private bucket you can access, supply the [R2 environment settings](../pubmed/#optional-r2-storage) securely. These commands download missing local indexes and build a new DuckDB file. They do not upload anything.

```bash
set -eu
umask 077
export PATH="$PWD/.venv/bin:$PATH"
python data/arxiv/arxiv_r2.py .local/arxiv --restore-catalog
python data/arxiv/text_archive.py --verify
python data/arxiv/ranking.py --restore-counts
python data/arxiv/ranking.py
python data/arxiv/ranking.py --check
python frontier init
```

Keep the catalog, the locator and the citation file alongside `.local/arxiv/reading.duckdb`. The database stores the ranked counts and refers to the local Parquet files by absolute path. Build once per location. Run `--check` on an existing file. The [aggregate reference](ranking-316.json) records the three snapshots' overlap.

<a id="search-offline"></a>
## Search titles and abstracts

```bash
uv run --locked python frontier search arxiv --cited --limit 5
uv run --locked python frontier search arxiv "value of information" --titles --available
uv run --locked python frontier --json search arxiv "value of information" --cited --available --unseen
```

The [notebook](../../frontier/#look-up-evidence) searches titles and abstracts, including the entire metadata catalog unless you apply filters. `--available` filters on the presence of nonempty Markdown. A nonempty extraction may still be incomplete. `--cited` sorts the matching records by citation count. Use `--unseen` to skip identifiers already in your notes.

The `papers` view includes citation counts and extraction locations. `readable` contains the rows with nonempty text, including papers without a recorded citation. `top_million` is drawn from the whole catalog by citation count, including works missing from the Markdown collection.

```bash
uv run --locked python - <<'PY'
import duckdb
with duckdb.connect(".local/arxiv/reading.duckdb", read_only=True) as db:
    result = db.sql("""
        SELECT arxiv_id, title, citation_count, citation_rank, tied
        FROM top_million
        WHERE has_text AND list_contains(categories, 'cs.AI')
          AND contains(lower(title), 'value of information')
        ORDER BY list_position LIMIT 10
    """)
    for row in result.fetchall():
        print(row)
PY
```

## Look up PubMed candidates

The [DOI comparison](README.md#look-for-related-pubmed-records) yielded 184,775 candidate pairs. Of those, 136,102 have preprint text, covering 135,897 distinct PubMed records. These counts describe potential reading material. A [shared DOI can be misleading](review.md), and the preprint can differ from the published paper.

With `.local/publication-links.parquet` available, run the following SQL in the reading database from the repository root.

```sql
SELECT count(*) AS pairs_with_text,
       count(DISTINCT preprint) AS preprints_with_text,
       count(DISTINCT article) AS pubmed_records
FROM '.local/publication-links.parquet'
JOIN readable ON preprint = 'arxiv:' || arxiv_id;
```

## Search the Markdown offline

The optional [local mirror](text_mirror.py) adds 29.73 GB (27.69 GiB) for all 869 compressed files. The DuckDB views refer to those exact files. Searching never writes out the 108.78 GB of expanded text. A new phrase across the entire collection can still read nearly 30 GB from disk.

Use a private local directory. Run `text_archive.py --verify` once to get the locator and manifest from the R2 copy. Skip that step if you already [prepared a reader](#prepare-a-reader). Run the following from the repository root.

```bash
umask 077
uv run --locked python data/arxiv/text_mirror.py
uv run --locked python data/arxiv/text_mirror.py --download --mib-per-second 12
uv run --locked python data/arxiv/text_search.py --build
```

The first command reports missing files and bytes without contacting R2. The second reads R2 at a configurable target rate, verifies each compressed file against the pinned SHA-256 and makes it visible only on success. Repeat it after an interruption to reuse verified files. A conflicting file stops the transfer. For a full checksum audit without network access, run `text_mirror.py --check`. That reads every compressed file locally.

The optional `--build` step creates `.local/arxiv/markdown-64afbfa92b18/fulltext.duckdb` once. It checks IDs and word counts against the locator. The `papers` and `locations` views refer to absolute paths. Open the database read-only for ad hoc SQL. Moving the mirror requires building the views again at the new location.

Use [the search command](text_search.py) for repeatable literal searches. It runs offline and can work before the entire download finishes if every file in the requested selection is present.

```bash
uv run --locked python data/arxiv/text_search.py "value of information" --division q-bio --year 2005
uv run --locked python data/arxiv/text_search.py "value of information" --limit 5
uv run --locked python data/arxiv/text_search.py "value of information" --cited --limit 5
```

Search requires every supplied phrase in the same paper's Markdown and ignores case. It treats punctuation literally. `--division` selects the primary archive and `--year` the first submission year. A phrase can appear in references, and differences in OCR or line breaks can hide a match.

The result includes the selection size, total matches, example papers and a path to a small Parquet file of matching identifiers. `--limit 0` returns only the summary and path. Repeat searches reuse the IDs even if the example limit or ordering changes. `--no-cache` disables reading and saving these results. The cache key includes the release, engine version, phrases, division and year.

By default the newest examples come first. `--cited` uses [the local citation file](#prepare-a-reader) and shows only examples with a recorded count. The overall count and ID file still cover every match. For example, the following query joins an ID file to the local `reading.duckdb` catalog. Supply the path printed as `ids`.

```sql
SELECT arxiv_id, title, citation_count
FROM papers SEMI JOIN read_parquet('path-to-matching-ids.parquet') USING (arxiv_id)
ORDER BY citation_count DESC NULLS LAST, arxiv_id LIMIT 10;
```

### Compare the two searches

On the 1,730,536 papers with text, the literal phrase “value of information” matched 254 catalog records by title or abstract and 2,863 Markdown documents. The overlap was 248. Searching both sources found 2,869 distinct IDs. These are candidate mentions. A reference list alone can trigger a match.

To reproduce the comparison in `reading.duckdb`, use the ID file from the whole-collection query above. `readable` restricts the metadata side to the same papers.

```sql
WITH checked AS (
    SELECT regexp_matches(r.title, 'value of information', 'il')
             OR regexp_matches(r.abstract, 'value of information', 'il') AS metadata_match,
           m.arxiv_id IS NOT NULL AS text_match
    FROM readable r LEFT JOIN read_parquet('path-to-matching-ids.parquet') m USING (arxiv_id)
)
SELECT countif(metadata_match AND text_match) AS both,
       countif(metadata_match AND NOT text_match) AS metadata_only,
       countif(text_match AND NOT metadata_match) AS text_only
FROM checked;
```

## Read one paper

The first command checks the local locator and prints the row's position and length. The second checks the individual cache, then the local compressed file, then R2 if needed. Add `--offline` to forbid a cloud fetch. The script prints the absolute file path, request count and bytes transferred. Repeating the second command verifies the local paper's identity, size and hash without network access.

```bash
uv run --locked python data/arxiv/text_reader.py arxiv:1207.1394
uv run --locked python data/arxiv/text_reader.py arxiv:1207.1394 --cache
```

For an explicit new file, use `--out .local/example.md` in place of `--cache`. Old identifiers such as `math/0312511` work too. Omit the version suffix. The reader asks for the footer and the ID and text columns of a single row group. For remote parts up to 1 MiB it reads and hashes the whole object in one request. A row group can contain hundreds of papers. The transfer can be much larger than the paper.

## Create a private copy

Use the existing [catalog setup](README.md#build-a-local-catalog) first. Check storage and request charges with your provider and use a private bucket. No subscription to Hugging Face is needed. The dry run fetches only the pinned public file listing.

```bash
uv run --locked python data/arxiv/text_archive.py
```

The following commands **write to R2**. They use the same settings as the reader. The text importer reads and checks each file in memory, with two workers by default. It skips the large Arrow cache created by loading the whole dataset with `datasets`. No PDF, TeX bundle or unpacked Markdown corpus is needed on disk.

```bash
uv run --locked python data/arxiv/text_archive.py --publish
uv run --locked python data/arxiv/ranking.py --counts-only
uv run --locked python data/arxiv/ranking.py --backup-counts
```

The importer checks the [pinned file list](https://huggingface.co/datasets/ragarwal/arxiv-markdown/tree/64afbfa92b18789ab91e5f6cb84543202187d49a), SHA-256 digests and partition fields. Under `keep/arxiv/markdown/v1/64afbfa92b18/` it creates the original Parquet objects conditionally, validates their sizes and ETags, then writes `locator.parquet` and finally `manifest.json`. It checks for overlapping expiration rules. After interruption repeat `--publish` to reuse verified objects. Use `--verify` to check the committed inventory and restore the locator without downloading all the papers again.

The citation step reads the pinned 333 MB source, keeps three columns and checks a digest of the sorted values. The backup under `keep/arxiv/citations/v1/417e40a7e2d4/` is 3.4 MB. After the first upload, follow the reader steps using the same local catalog or restore it on another machine if you also copied the [metadata](README.md#optional-private-storage).
