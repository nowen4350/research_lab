# US industry, places and health

The [first release](us-v1.json) connects national industry flows with county data and adds a separate monthly logistics sample. Each of the six archives has a source URL, byte count and digests. The release contains 54,741,419 compressed bytes. The ZIP files, R2 receipt and database stay private.

## Choose a collection

`just collections list` shows the collection name, input, transfer method, reader, output tables and upstream URL. The default `us-v1` uses all six sources. `geography-v1` uses just the Census points and county overlaps.

With the first release cached, these commands make a smaller database offline. The subset references the same two compressed archives by SHA-256. No new input copies or R2 writes are needed. Keep the output lock with the study. Use a fresh path for a new lock.

```sh
just collections subset --collection geography-v1 --out .local/geography.json
just collections build --lock .local/geography.json
```

If starting with an empty cache, use `refresh --collection geography-v1` with a fresh `--out` to fetch only those two sources. The resulting upstream edition may differ. A subset receipt exists on R2 only after publishing that specific lock.

## Rebuild or query

Run from the repository root. `just collections` verifies the local archives offline. `build` checks them, builds a missing database and prints its path. A repeat checks the saved source ID, recipe version and table counts. Use a fresh `--root` for an independent rebuild. Configure the existing private research bucket environment for R2 commands only.

```sh
just collections verify
just collections restore
just collections build
```

Recipe 2 writes `<release>-v2/data.duckdb` and a private checksum receipt beside any earlier local build. A warm build checks the file digest before opening it. If the check fails, rebuild with a fresh cache directory. It removes an internal DLA view whose temporary input had expired. The seven study tables, input hashes and published receipt are unchanged. Compare `just verify-collections .local/collections` with `just replay collections-v1 collections .local/collections` to run both the current and original readers from the same six compressed files.

Use the printed path with DuckDB in read-only mode. This query asks how many counties have both a county business total and a county health estimate. Count each county once, even when many measures were reported. The first release gives 3,142 matches. Geography vintages differ, so inspect unmatched codes for each study.

```sql
SELECT count(DISTINCT county_fips)
FROM business SEMI JOIN health USING (county_fips)
WHERE naics = '------';
```

For an industry question, inspect the largest published intermediate inputs to hospitals. The amounts are national totals in millions of dollars. Industry codes here follow BEA's summary classification.

```sql
SELECT industry_name, row_name AS input, amount
FROM bea
WHERE series = 'use' AND industry_name ILIKE '%hospital%'
  AND amount IS NOT NULL
ORDER BY amount DESC LIMIT 10;
```

## What the tables measure

| Table | Coverage and interpretation |
| --- | --- |
| `bea` | [BEA input-output accounts](https://www.bea.gov/industry/input-output-accounts-data). The archive contains 15 workbooks including detailed 2017 tables. The local selection has three 2023 matrices of 71 by 71 cells. Supply and use have commodity rows and industry columns in millions of dollars. Requirements have industry rows and columns and measure direct and indirect output per unit of final demand. Keep `raw` for published ellipses, which have null numeric amounts. |
| `business` | [2023 County Business Patterns](https://www.census.gov/data/datasets/2023/econ/cbp/2023-cbp.html). 1,100,961 county and industry rows with establishments, employment, payroll and flags. These are aggregates. Select one NAICS level to avoid counting subtotals twice. No named company roster or supplier links. |
| `points` | [2023 Gazetteer](https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.2023.html). 33,791 Census ZIP Code Tabulation Areas (ZCTAs) with internal coordinates. Postal delivery codes and street addresses can differ. Keep leading zeroes. |
| `areas` | [2020 geographic relationships](https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2020.html). 47,863 rows including 46,960 pairs with both codes. 10,186 ZCTAs intersect multiple counties. Land area alone cannot assign people, patients or dollars. |
| `health` | [CDC PLACES 2025 release](https://chronicdata.cdc.gov/dataset/swc5-untb). 229,298 estimates across 40 measures using 2022 and 2023 data. The 80 US rows have a null county key. Filter by year, measure and estimate type and retain uncertainty intervals. County estimates cannot establish individual risk or causation. |
| `items`, `changes` | [DLA PUB LOG](https://www.dla.mil/Information-Operations/Services/Applications/PUB-LOG/ProceduresManuals/). The November 27, 2026 package supplied two change archives. `items` contains 4,826 added and 2,039,194 changed National Item Identification Numbers. `changes` counts lines by file and operation, including the empty item deletion file. CAGE lines can hold multiple codes. These counts cannot establish firm counts, deliveries or supplier relationships. |

Keep procurement, shipment manifests and firm-level identifiers separate until a source establishes the relationship. A useful next study could compare the county distribution of health establishments with one CDC access measure while accounting for coverage and geographic changes. A separate concordance would be needed to map detailed NAICS industries into BEA groups.

## Refresh safely

```sh
just collections refresh --only logistics --out .local/next.json
diff -u data/collections/us-v1.json .local/next.json
just collections build --lock .local/next.json
just collections publish --lock .local/next.json
just collections verify --lock .local/next.json
```

Refresh is manual. Omit `--only logistics` for all six URLs. A selective refresh needs the other pinned ZIPs locally. Choose a new output path each time. Review changed coverage, counts and hashes before publishing and committing a new numbered lock. An identical release needs no publication. When the prior archive is cached, a different compression of the same downloaded text or DLA members reuses its existing identity. Provider ZIPs retain byte-level identity. For new annual editions add a versioned source definition and preserve the old reader. Use `--root` consistently to override `.local/collections`.

The [fetcher](fetch.py) preserves provider ZIPs, compresses plain data and uses conditional HTTP ranges for the two nested DLA ZIPs. It checks CRCs without installing the DVD software. The [builder](build.py) expands selected inputs in a temporary directory and checks the tables. [Publication](store.py) checks lifecycle rules and conservatively adds the whole proposed batch to a live bucket listing. It refuses a projected total at or above one decimal TB. Other writers can change the bucket independently.

Objects use `keep/collections/v1/sha256/`. The compressed receipt under `releases/` is written last. Restore checks the receipt, skips matching files and validates downloads before replacing damaged cache entries. Only the release lock and recipes belong in Git.

## Add an input

1. Define a `Source` in [catalog.py](catalog.py). Supply the public URL, exact archive member, delimiter, projection and a validation predicate for each output table. Use `plain` for text that needs compressing and `zip` for an upstream archive. For CSV inputs the table name is the group key. The reader preserves codes as strings unless the projection explicitly casts them. Per-source transfers are bounded at 125 MB for this small-file pipeline.
2. Give the group a new versioned name in `GROUPS`. Reuse earlier definitions by value and preserve existing groups and URLs. A group can contain a single table. A new source edition gets a fresh definition. When a transform changes, bump the recipe and keep the recorded reader revision for prior studies. The [release code](release.py) binds the original format to `us-v1` and stores the group name on newer formats.
3. For a new file layout, add a reader in [build.py](build.py). Keep transfer details in [fetch.py](fetch.py), archive validation in [release.py](release.py), and publication in [store.py](store.py). Keep all required tables nonempty. Document partial validation when some rows legitimately lack values.
4. Test with invented records first. [The tests](test_collections.py) show a new one-table group, an offline subset, a selective update and a restore after interrupted publication. Run `just qa`, then check a real candidate with an empty and a warm cache before adding a reviewed lock. Keep private ZIPs and DuckDB files outside Git.

For multi-gigabyte sources use the [specialized warehouse loaders](../). Publish smaller reusable study transformations via [versioned DuckDB inputs](../marts/).
