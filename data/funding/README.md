# Federal assistance and research publications

For the two R01 cohorts alone, [the reduced ledgers](../marts/#choose-the-population) retain the relevant actions, publication links, year lookups and adjacent fiscal years in about 8.3 MiB. Run `uv run --locked python research/grant-traces/verify_marts.py .local/marts` with just those two versions.

Start with [the grant study](../../research/grant-traces/). Run `just verify-funding "$FUNDING"` to check the current files, both study years, a ledger comparison and a reviewed paper offline. Here `FUNDING` names a private directory with `cache/` and `years/`. For a new installation, use `export FUNDING="$PWD/.local/funding"` from the repository root.

## What the snapshot covers

The [45-file inventory](inventory-v1.json) covers 16,929,295,552 compressed source bytes. The projected tables occupy 1,955,186,459 bytes. This reduction comes from selecting columns and rows as well as compressing them. The original ZIPs stay available for other questions.

| Release | Coverage | Rows |
| --- | --- | ---: |
| [Treasury assistance](assistance-v1.json) | FY2007–24 all agencies, FY2025–26 HHS, NSF and Defense only | 12,161,729 grant actions out of 118,302,273 assistance records |
| [NIH links](nih-links-v1.json) | Annual project–PMID deliveries for 2007–25 | 5,262,243 |
| [2016](nih-projects-fy2016-v1.json) and [2019](nih-projects-fy2019-v1.json) NIH projects | Two annual files | 151,960 |

The [monthly file list](https://api.usaspending.gov/docs/endpoints) on December 18, 2026 had no full all-agency file for FY2025, FY2026 or FY2027. Compare the same agencies over time. A drop at the 2024 boundary in the combined table has a mechanical explanation. The archive excludes contracts and subawards.

## Look up an award

The catalog opens compressed local files in an in-memory DuckDB connection. Supply only the manifests you mean to combine. It rejects duplicate years for a source and overlapping all-agency and individual-agency partitions. No wildcard selects a newer release.

```bash
uv run --locked python -m data.funding.catalog "$FUNDING/cache" \
  data/funding/assistance-v1.json \
  --sql "SELECT fy, award_id, count(*) actions, sum(obligation) net
         FROM actions WHERE fain = 'P20GM103446' AND agency = '075'
         GROUP BY fy, award_id ORDER BY fy"

just grant-trail "$FUNDING" 37122368
just grant-trail "$FUNDING" 37122368 research/micromachines/awards.json
```

Omit `--sql` to see the row counts. Add `--deep` to verify the Parquet digests first. The study checks perform that verification. The [paper lookup](../../research/grant-traces/#follow-one-paper) returns matches and sources, including missing and ambiguous matches.

The following smaller manifests are sufficient for the [two-cohort study](../../research/grant-traces/transfer.md). The Treasury files below are subsets of the full release. Load one scope at a time.

| View | Unit | Versioned inputs |
| --- | --- | --- |
| `actions` | One prime award action, including amendments and decreases | [All agencies, FY2016](assistance-fy2016-v1.json) and [FY2019](assistance-fy2019-v1.json) |
| `projects` | One ExPORTER application record, including continuations and supplements | [FY2016](nih-projects-fy2016-v1.json) and [FY2019](nih-projects-fy2019-v1.json) |
| `links` | A project number and PMID as delivered in an annual link file | [2007–2025](nih-links-v1.json) |

**Which dollars?** The [Treasury source](https://www.usaspending.gov/download_center/award_data_archive) includes all financial assistance. The local view follows [USAspending’s grant mapping](https://github.com/fedspendingtransparency/usaspending-api/blob/master/usaspending_api/awards/v2/lookups/lookups.py) for grants and cooperative agreements. It keeps `02` through `05`, `F001` and `F002` in every fiscal year. Contracts and subawards have separate sources. Sum signed `federal_action_obligation` once per transaction in the specified window. Award totals can repeat on every action. An obligation is a commitment. Cash disbursements and research results require separate measures. See [Treasury's guide](https://www.usaspending.gov/federal-spending-guide) and [field definitions](https://www.usaspending.gov/data-dictionary).

**Which paper?** The [ExPORTER dictionary](https://report.nih.gov/exporter-data-dictionary) distinguishes application IDs, core projects and publications. Deduplicate `(project, pmid)` across deliveries. The 19 files contain 5,262,243 records, 5,204,244 distinct associations and 2,003,436 distinct PMIDs. A project number can span years and a paper can cite several projects. Use the publication year from the pinned paper library for chronology. [NIH explains](https://report.nih.gov/faqs) how SPIRES combines support records. A missing link leaves the relationship unknown.

## Build the local tables

Obtain the raw ZIPs from an existing private copy, an authorized R2 backup or the public providers. Only the explicit fetch steps below access the network after dependency setup. Treasury rotates its monthly files and NIH can revise older extracts. If new bytes arrive under the same name the pinned download stops. A backup of the original bytes is necessary when the provider no longer serves them.

```bash
uv sync --locked
mkdir -p "$FUNDING/raw"
for lock in data/funding/{assistance,nih-projects-fy2016,nih-projects-fy2019,nih-links}-v1.json; do
    # Optional on a new machine. Use one of these if the files are missing.
    # uv run --locked python -m data.funding.store "$lock" --restore "$FUNDING/raw"
    # uv run --locked python -m data.funding.sources "$FUNDING/raw" "$lock" --download
    uv run --locked python -m data.funding.extract "$lock" "$FUNDING/cache" --build "$FUNDING/raw"
done

# Regenerate the private years if missing, then verify the whole release.
uv run --locked python research/grant-traces/compare_readers.py "$FUNDING" \
  --pubmed "$PUBMED_ROOT/native/full.duckdb"
just verify-funding "$FUNDING"
```

The [loader](extract.py) reads the requested CSV columns directly from each ZIP member in Arrow batches. It verifies partition identity, fiscal year and agency, keeps fixed-point dollars and preserves leading zeroes in codes. The Parquet files use Zstandard level 5. When the transaction and base descriptions agree, a Boolean records that they share the same text. The [catalog](catalog.py) restores both original fields including independent nulls.

Cache paths include the input SHA-256, filename, and a digest of the reader code and Arrow version. Temporary partitions are promoted only after their data and receipt are complete. A new reader or source produces a different path. Omit `--build` for an offline integrity check. Keep the matching receipts with their Parquet files.

## How to check a change to the reader

The original FY2016 and FY2019 studies selected codes `02`–`05`. A raw-file scan found the additional codes in historical files as far back as FY2010. In the three FY2026 agency files alone, `F001` and `F002` added 246,239 actions. The corrected reader retained all original rows and added 248,564 across the archive. The [reader comparison](../../research/grant-traces/compare_readers.py) reruns both cohorts against the same ZIPs and PubMed years. The four extra actions in FY2016 and 84 in FY2019 affected no matched project. Every aggregate and both lists were unchanged.

`uv run --locked python -m data.funding.inventory "$FUNDING" --check` verifies the current receipts and Parquet digests, then compares counts for every retained code with the recorded distribution. Add `--raw "$FUNDING/raw"` for an independent recount from the Treasury ZIPs. It also stops on unfamiliar grant or cooperative-agreement labels. Use `--record "$FUNDING/next.json"` instead of `--check` when preparing a new inventory with `--raw`.

For an exact historical replay, the [pinned code](../../releases/grants-v2.json) and the matching older cache are both required. When the older cache is missing, use the original code on the same ZIPs. Run from the repository root with an absolute `FUNDING` path.

```bash
mkdir -p "$FUNDING/versions"
old=$(mktemp -d "$FUNDING/versions/grants-v2.XXXXXX")
git archive 12be251289f3a3d847cfff197819e3b4e2429b4c | tar -xf - -C "$old"
(
    cd "$old"
    for lock in data/funding/{assistance-fy2016,nih-projects-fy2016,assistance-fy2019,nih-projects-fy2019,nih-links}-v1.json; do
        uv run --locked --no-dev python -m data.funding.extract "$lock" "$FUNDING/cache" --build "$FUNDING/raw"
    done
)
just replay grants-v2 grant-review "$FUNDING"
```

## Preserve a new source release

1. Use Treasury's [monthly file list](https://github.com/fedspendingtransparency/usaspending-api/blob/master/usaspending_api/api_contracts/contracts/v2/bulk_download/list_monthly_files.md) for `assistance`. Choose fiscal-year `Full` files and preserve their exact filenames. An all-years `Delta` is a change file. It cannot establish a complete year. The CSV packaging date inside a ZIP can differ from the outer date.
2. Use NIH's [annual downloads](https://reporter.nih.gov/exporter). Name the unmodified ZIPs `NIH-projects-YYYY.zip` or `NIH-links-YYYY.zip` as appropriate. Keep each new group in a fresh private folder.
3. Run `uv run --locked python -m data.funding.sources "$FUNDING/new" "$FUNDING/candidate.json" --pin`. Check the year and agency list, compressed bytes, row counts and study assumptions before promoting a small JSON manifest under a new name. The command validates ZIP membership and CRCs. SHA-256 identifies file contents. MD5 checks single-part object transfers.
4. For an authorized private backup, use the [existing R2 configuration](../pubmed/) and `uv run --locked python -m data.funding.store "$FUNDING/candidate.json" --publish "$FUNDING/new"`. Replace `--publish "$FUNDING/new"` with `--verify` to check the saved receipt and object headers.

The [store](store.py) checks lifecycle rules against `keep/usaspending/v1/`. It stores original compressed files by digest, skips matching objects, verifies size and checksums, and creates the release receipt last. A restore also hashes the downloaded bytes. Single-part uploads are bounded at 5 GB and each release at 25 GB. A receipt covers exactly its manifest. The bucket and local tables stay private. Publish only recipes, hashes, tests and reviewed aggregates.
