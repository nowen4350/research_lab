# Research collections

The [first release](us-v1.json) connects national industry flows with county data and adds a separate monthly logistics sample. Each of the six archives has a source URL, byte count and digests. The release contains 54,741,419 compressed bytes. The ZIP files, R2 receipt and database stay private.

## Choose a collection

See [imaging, cases and medical supply chains](clinical.md) for 14 additional snapshots, coverage limits and a check of the links between them.

`just collections list` shows the collection name, input, transfer method, reader, output tables and upstream URL. The default `us-v1` uses all six sources. `geography-v1` uses just the Census points and county overlaps.

Each named snapshot builds a separate DuckDB file. Pick the smallest set needed for a question. The [health guide](health.md) describes all 12 Medicare, FDA and PMC inputs and their refresh procedures.

| Collection | What the pinned data supports |
| --- | --- |
| [contracts-v1](contracts-v1.json) | [USAspending](https://www.usaspending.gov/download_center/award_data_archive) 4,490,292 FY2025 Defense contract actions. The archive keeps all 297 columns. The local table projects 20, including signed obligations and award keys. There are 4,104,152 distinct award keys. |
| [subawards-v1](subawards-v1.json) | FY2025 Defense procurement subawards from the [USAspending bulk export](https://www.usaspending.gov/download_center/custom_award_data). All 146,094 rows reported by the export are present. The ZIP keeps 118 columns. Refresh asks Treasury to prepare a new export and can take several minutes. |
| [subaward-sample-v1](subaward-sample-v1.json) | Ten pages of 100 FY2025 Defense procurement subawards sorted by descending reported amount. Pages overlap. Retain page and position for audit. Never use this search sample for totals. |
| [publog-v1](publog-v1.json) | Complete December 2026 [DLA PUB LOG](https://www.dla.mil/Information-Operations/Services/Applications/PUB-LOG/ProceduresManuals/) DVD ZIP. The database indexes 475 files by path, size and CRC. The proprietary tables remain archived. Use `us-v1` for item changes. Neither table establishes supplier relationships. |
| [production-v1](production-v1.json) | [2017 NAICS lookup](../../research/material-paths/production.md) and detailed BEA supply, use and total requirements. Reuses the US archive by digest. |
| [energy-materials-v1](energy-materials-v1.json) | [DOE material quantities](https://apps.openei.org/EMPD/resources) for wind and solar, subassembly fractions and end uses. Four negative nickel entries are isolated. |
| [mines-v1](mines-v1.json) | [MSHA register](https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp) aggregated by state, mine type, status and primary SIC. The compressed source stays private. |
| [enduses-v1](enduses-v1.json) | [USGS industry links](../../research/material-paths/enduses.md) from 76 commodity tables. Join on sheet and row_no. |
| [yearbook-v1](yearbook-v1.json) | [USGS selected series](https://doi.org/10.5066/P14BRF29) for production, capacity and consumption. Keep original units and flags. |
| [uslci-v1](uslci-v1.json) | [Process inputs and outputs](../../research/material-paths/recipes.md) from the US Life Cycle Inventory. |
| [naics-revisions-v1](naics-revisions-v1.json) | [Census 2002–2017 concordances](../../research/material-paths/enduses.md) including split and merged industries. |
| [batpac-manual-v1](batpac-manual-v1.json) | [Battery management components](assembly.md#battery-management-components) from Argonne's public version 5 manual. |
| [assembly-v1](assembly.md) | Six IKEA product models with 210 named parts, hierarchy, sizes and rendering materials. Noncommercial license. |
| [minerals-v1](minerals-v1.json) | [USGS 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) statistics across 89 chapter labels, including 720 import-source rows. Keep period, unit, detail, raw suppression codes and footnotes. See the [material graph](../../research/material-paths/). |
| [filers-v1](filers-v1.json) | Four [SEC submissions mirror](https://huggingface.co/datasets/syncster-data/economic-data/blob/10990903244941e14a354db9882057f32968a2a7/sec/README.md) company files. 990,482 unique CIKs with selected identifiers, former names and classifications. No filing text. Mirror coverage and freshness are unverified against EDGAR. |
| [freight-v1](freight-v1.json) | [DOT FAF6.0](https://www.bts.gov/faf) 2022 state freight estimates. 599,529 rows by geography, mode, commodity and trade type. Weight in thousand short tons and value in millions of 2022 dollars. The ZIP includes code tables. |
| [storms-v1](storms-v1.json) | [NOAA storm event details](https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/) for 2022 and 2025. 69,887 and 73,505 rows. Distinguish zones from counties and preserve damage suffixes. These are event reports, not measured shipment delays. |
| [atlas-v1](atlas-v1.json) | [Harvard Growth Lab](https://atlas.hks.harvard.edu/data-downloads/) [HS92 goods](https://doi.org/10.7910/DVN/T4CHWJ) v18, 1995–2024. Includes national totals by product, bilateral totals across goods, [classifications](https://doi.org/10.7910/DVN/3BAL1O) v12, [growth projections and complexity rankings](https://doi.org/10.7910/DVN/XTAQMC) v12 and [product space](https://doi.org/10.7910/DVN/FCDZBN) v4. The 4,316 top edges are a visualization subset. |
| [atlas-bilateral-v1](atlas-bilateral-v1.json) | HS92 v18 country × partner × six-digit goods × year. Four disjoint tables from `trade_1995_1999` through `trade_2020_2024`. Use one reporting side and flow direction to avoid counting a shipment twice. |
| [atlas-services-v1](atlas-services-v1.json) | [Services](https://doi.org/10.7910/DVN/NDDMSN) v4, 1980–2024. Country and world series only. |
| [atlas-conversions-v1](atlas-conversions-v1.json) | [Weighted classification conversions](https://doi.org/10.7910/DVN/6AADMR) v3. The original HS92 to SITC3 CSV lacks a source code column. Exclude `incomplete_hs92_to_sitc3` from mappings. |
| [trade-v1](trade-v1.json) | [Census goods trade](https://www.census.gov/foreign-trade/balance/) in millions of dollars, 9,217 partner-year rows across 263 codes from 1985 through partial 2026. IYR and EYR are imports and exports. Regions overlap countries. Unreleased months can appear as zeros. |
| [trademarks-v1](companies.md#trademark-cases) | 14,456,825 distinct cases and 33,297,154 owner records through November 2026. |
| [gleif-v1](companies.md#legal-entities) | Legal entities, reported relationships and parent reporting exceptions. |
| [patents-v1](patents-v1.json) | 280,574 distinct applications from the 2025 filing partition of a [third-party USPTO mirror](https://huggingface.co/datasets/trentmkelly/uspto-patent-data). The [29 shard checksums](patent-parts.json) pin the compressed Parquet. This is unsuitable for estimating final grant rates. |
| [openalex-v1](openalex-v1.json) | [OpenAlex](https://openalex.org/) title search for cholangiocarcinoma, ordered by citations, first 2,000 works. Of 88,514 reference edges, 29,191 link two selected works. Retain external targets. Citation rank biases the selection toward older work. |
| [medicare-v1](health-medicare-v1.json) | CMS geography for 2014–2024, drug spending, hospitals and services. Reviewed name mapping is needed to link drug names to FDA products. |
| [openfda-drug-v1](health-openfda-drug-v1.json) | Products, submissions, recalls and shortages. The 12,000 adverse event reports cover one nonrandom file of 36 in 2026 Q3. Avoid rate or signal estimates. |
| [pmc-drug-safety-v1](health-pmc-drug-safety-v1.json) | 1,293 CC BY or CC0 articles selected by title from 2023–2025. Only 1,101 include body text. |

With the first release cached, these commands make a smaller database offline. The subset references the same two compressed archives by SHA-256. No new input copies or R2 writes are needed. Keep the output lock with the study. Use a fresh path for a new lock.

```sh
just collections subset --collection geography-v1 --out .local/geography.json
just collections build --lock .local/geography.json
```

If starting with an empty cache, use `refresh --collection geography-v1` with a fresh `--out` to fetch only those two sources. The resulting upstream edition may differ. A subset receipt exists on R2 only after publishing that specific lock.

## Rebuild or query

Run from the repository root. `just collections` verifies the local archives offline. `build` checks them, builds a missing database and prints its path. A repeat checks the saved source ID, recipe version, reader pins and table counts. Use a fresh `--root` for an independent rebuild. Configure the existing private research bucket environment for R2 commands only.

```sh
just collections verify
just collections restore
just collections build
```

For example, with the default database built, attach it to Medicare. Restore reads the pinned compressed archives from R2. Skip that step if they are cached. SQL uses verified local files, accepts a single read-only query and disables external access. The base alias is always `base`. Repeat `--attach` for additional databases.

```sh
just collections restore --collection medicare-v1
just collections build --collection medicare-v1
just collections sql --collection medicare-v1 --attach us=us-v1 -c "
  SELECT count(DISTINCT bene_geo_cd) AS matched
  FROM base.medicare_geography SEMI JOIN us.health ON bene_geo_cd=county_fips
  WHERE year='2024' AND bene_geo_lvl='County'"
```

The snapshots share 3,143 county codes. This checks identifier coverage only. The reporting periods and populations differ.

For Defense, check whether a prime award has any recorded action in the same fiscal year. Use a semi join because one award can have many actions. The annual export matches 135,347 of 146,094 rows. The search sample separately matches 966 of 1,000 rows. A subcontract can reference an award with no action in the selected year.

```sh
just collections sql --collection subawards-v1 --attach prime=contracts-v1 -c "
  SELECT count(*) FROM base.subawards
  SEMI JOIN prime.contracts ON prime_key=contract_award_unique_key"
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

Keep procurement, shipment manifests and firm-level identifiers separate until a source establishes the relationship. A useful next study could compare the county distribution of health establishments with one CDC access measure while accounting for coverage and geographic changes. Use the production crosswalk for 2017 NAICS only. Later vintages need a separate concordance.

### Harvard Atlas

Use [the medical goods study](../../research/export-entry/) for example joins. Keep product codes as strings, including leading zeros. Use the dictionary and classification for the same revision and level. Trade is in current USD. A country pair records trade across borders. It does not identify a producer, owner or production input.

The [manifest](atlas-files.json) pins 56 original Dataverse files by dataset, version, file ID, bytes and MD5. [The loader](atlas.py) checks the raw contents on acquisition and rebuild. Restore a collection from the compressed lock for exact replay. The full set represents 16.64 GB of CSV. The bilateral build needs space beside the database for one expanded file at a time, up to 5.6 GB. For a new edition keep the old manifest, add new versioned groups, check original file metadata and compare codes and date coverage before promoting new locks.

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

1. Define a `Source` in [catalog.py](catalog.py). Supply the public URL, exact archive member, delimiter, projection and a validation predicate for each output table. Use `plain` for text that needs compressing and `zip` for an upstream archive. For CSV inputs the table name is the group key. The reader preserves codes as strings unless the projection explicitly casts them. The default cap is 125 MB. For larger archives set an explicit byte ceiling and use a streaming transfer. Keep temporary space for the largest expanded member on disk, using `TMPDIR` if necessary.
2. Give the group a new versioned name in `GROUPS`. Reuse earlier definitions by value and preserve existing groups and URLs. A group can contain a single table. A new source edition gets a fresh definition. [Reader pins](readers.json) hold a digest of the code behind each reader, and of the columns each published CSV group selects. After an edit, only the groups using that reader refuse to open until you update its digest. Also raise its `revision` if any table changes. That builds a new database beside the old one. Leave the revision alone only after a full rebuild gives identical tables. The shared `RECIPE` stays at 2. The [release code](release.py) binds the original format to `us-v1` and stores the group name on newer formats.
3. For a new file layout, add a reader in [build.py](build.py). Register its module in [readers.py](readers.py) and pin it. Keep transfer details in [fetch.py](fetch.py), archive validation in [release.py](release.py), and publication in [store.py](store.py). Keep all required tables nonempty. Document partial validation when some rows legitimately lack values.
4. Test with invented records first. [The tests](test_collections.py) show a new one-table group, an offline subset, a selective update and a restore after interrupted publication. Run `just qa`, then check a real candidate with an empty and a warm cache before adding a reviewed lock. Keep private ZIPs and DuckDB files outside Git.

For multi-gigabyte sources use the [specialized warehouse loaders](../). Publish smaller reusable study transformations via [versioned DuckDB inputs](../marts/).
