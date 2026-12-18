# Federal assistance and research publications

Start with [the grant study](../../research/grant-traces/). Run `just verify-grants "$FUNDING"` to check its saved results offline. Here `FUNDING` names a private directory with `cache/` and `years/`. For a new installation, use `export FUNDING="$PWD/.local/funding"` from the repository root.

## Look up an award

The catalog opens compressed local files in an in-memory DuckDB connection. Supply only the manifests you mean to combine. It rejects duplicate years for a source and overlapping all-agency and individual-agency partitions. No wildcard selects a newer release.

```bash
uv run --locked python -m data.funding.catalog "$FUNDING/cache" \
  data/funding/assistance-fy2016-v1.json \
  --sql "SELECT fy, award_id, count(*) actions, sum(obligation) net
         FROM actions WHERE fain = 'P20GM103446' AND agency = '075'
         GROUP BY fy, award_id"
```

Omit `--sql` to see the row counts. Add `--deep` to verify the Parquet digests first. The study always makes that check.

| View | Unit | Versioned inputs |
| --- | --- | --- |
| `actions` | One prime award action, including amendments and decreases | [All agencies, FY2016](assistance-fy2016-v1.json) and [FY2019](assistance-fy2019-v1.json) |
| `projects` | One ExPORTER application record, including continuations and supplements | [FY2016](nih-projects-fy2016-v1.json) and [FY2019](nih-projects-fy2019-v1.json) |
| `links` | A project number and PMID as delivered in an annual link file | [2007–2025](nih-links-v1.json) |

**Which dollars?** The [Treasury source](https://www.usaspending.gov/download_center/award_data_archive) includes all financial assistance. The local view keeps block, formula and project grants and cooperative agreements, codes `02` through `05`. Contracts and subawards have separate sources. Sum signed `federal_action_obligation` once per transaction in the specified window. Award totals can repeat on every action. An obligation is a commitment. Cash disbursements and research results require separate measures. See [Treasury's guide](https://www.usaspending.gov/federal-spending-guide) and [field definitions](https://www.usaspending.gov/data-dictionary).

**Which paper?** The [ExPORTER dictionary](https://report.nih.gov/exporter-data-dictionary) distinguishes application IDs, core projects and publications. Deduplicate `(project, pmid)` across deliveries. The 19 files contain 5,262,243 records, 5,204,244 distinct associations and 2,003,436 distinct PMIDs. A project number can span years and a paper can cite several projects. Use the publication year from the pinned paper library for chronology. [NIH explains](https://report.nih.gov/faqs) how SPIRES combines support records. A missing link leaves the relationship unknown.

## Build the local tables

Obtain the raw ZIPs from an existing private copy, an authorized R2 backup or the public providers. Only the explicit fetch steps below access the network after dependency setup. Treasury rotates its monthly files and NIH can revise older extracts. If new bytes arrive under the same name the pinned download stops. A backup of the original bytes is necessary when the provider no longer serves them.

```bash
uv sync --locked
mkdir -p "$FUNDING"
for lock in data/funding/{assistance-fy2016,nih-projects-fy2016,assistance-fy2019,nih-projects-fy2019,nih-links}-v1.json; do
    # Optional on a new machine. Use one of these if the files are missing.
    # uv run --locked python -m data.funding.store "$lock" --restore "$FUNDING/raw"
    # uv run --locked python -m data.funding.sources "$FUNDING/raw" "$lock" --download
    uv run --locked python -m data.funding.extract "$lock" "$FUNDING/cache" --build "$FUNDING/raw"
done
```

The [loader](extract.py) reads the requested CSV columns directly from each ZIP member in Arrow batches. It verifies partition identity, fiscal year and agency, keeps fixed-point dollars and preserves leading zeroes in codes. The Parquet files use Zstandard level 5. When the transaction and base descriptions agree, a Boolean records that they share the same text. The [catalog](catalog.py) restores both original fields including independent nulls.

Cache paths include the input SHA-256, filename, and a digest of the reader code and Arrow version. Temporary partitions are promoted only after their data and receipt are complete. A new reader or source produces a different path. Omit `--build` for an offline integrity check. Keep the matching receipts with their Parquet files.

## Preserve a new source release

1. Use Treasury's [monthly file list](https://github.com/fedspendingtransparency/usaspending-api/blob/master/usaspending_api/api_contracts/contracts/v2/bulk_download/list_monthly_files.md) for `assistance`. Choose fiscal-year `Full` files and preserve their exact filenames. An all-years `Delta` is a change file. It cannot establish a complete year. The CSV packaging date inside a ZIP can differ from the outer date.
2. Use NIH's [annual downloads](https://reporter.nih.gov/exporter). Name the unmodified ZIPs `NIH-projects-YYYY.zip` or `NIH-links-YYYY.zip` as appropriate. Keep each new group in a fresh private folder.
3. Run `uv run --locked python -m data.funding.sources "$FUNDING/new" "$FUNDING/candidate.json" --pin`. Check the year and agency list, compressed bytes, row counts and study assumptions before promoting a small JSON manifest under a new name. The command validates ZIP membership and CRCs. SHA-256 identifies file contents. MD5 checks single-part object transfers.
4. For an authorized private backup, use the [existing R2 configuration](../pubmed/) and `uv run --locked python -m data.funding.store "$FUNDING/candidate.json" --publish "$FUNDING/new"`. Replace `--publish "$FUNDING/new"` with `--verify` to check the saved receipt and object headers.

The [store](store.py) checks lifecycle rules against `keep/usaspending/v1/`. It stores original compressed files by digest, skips matching objects, verifies size and checksums, and creates the release receipt last. A restore also hashes the downloaded bytes. Single-part uploads are bounded at 5 GB and each release at 25 GB. A receipt covers exactly its manifest. The bucket and local tables stay private. Publish only recipes, hashes, tests and reviewed aggregates.
