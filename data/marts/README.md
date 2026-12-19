# Small, versioned DuckDB inputs

Keep the SQL with its study in Git. Give each query a named set of private tables, called a **mart**. A version can be one DuckDB file or a few files shared with other versions. Only the recipes, input identities, schemas, counts and checksums go into Git.

## Run a study

From the repository root, `just marts` lists the versions and table sizes using Git alone. With the private files in `.local/marts/`, run any of these commands.

```bash
just study-sql research/statistical-checks/interval_counts.sql
just study-sql research/cholangiocarcinoma/timeline.sql
just verify-marts
just verify-queries
```

Pass a different mart directory as the last argument if needed. [Statistics](../../research/statistical-checks/queries-v1.json) and [biliary research](../../research/cholangiocarcinoma/queries-v1.json) each specify the input version and checksums for their SQL. `study-sql` checks the selected file before running it. An edited query could have changed the population. To explore, choose the input explicitly.

```bash
just sql stats-v1 < research/statistical-checks/citation_rank.sql
just sql r01-2019-v1 .local/marts 'SELECT fy, sum(obligation) FROM actions GROUP BY fy'
```

The SQL commands display up to 100 rows for one SELECT or WITH query. Keep row-level output private. For several statements, use the same connection in Python. It provides read-only attached databases, unqualified table names, temporary tables and the version's variables. External file access is disabled after attachment.

```python
from data.marts import open_mart

with open_mart("r01-2016-v1", ".local/marts") as db:
    print(db.sql("SELECT getvariable('fy'), count(*) FROM projects").fetchall())
```

## Choose the population

| Version | Coverage | Private DuckDB files in the reference build |
| --- | --- | ---: |
| [stats-v1](locks/stats-v1.json) | All 160,136 screened studies and 278,022 interval mentions. Includes studies with no parsed pair. No abstract text. | 2.8 MiB |
| [intervals-v1](locks/intervals-v1.json) | The same population with the printed fragments, estimates and limits for [scale checks](../../research/statistical-checks/ratio_scale.sql). | 9.3 MiB |
| [cited-v1](locks/cited-v1.json) | Text and interval evidence for the 6,132 screened papers with at least 100 citing PMIDs. Use only for searches with that threshold. | 4.8 MiB |
| [corrections-v1](locks/corrections-v1.json) | Reuses the cited file and adds 218,619 erratum or retraction records from the full snapshot for the [notice search](../../research/statistical-checks/corrections.sql). | 15.5 MiB extra |
| [biliary-v1](locks/biliary-v1.json) | 32,084 topic records with titles, abstracts when present, scope and method flags. Includes broader biliary mentions. | 15.8 MiB |
| [r01-2016-v1](locks/r01-2016-v1.json) | New FY2016 parent R01s, same-year applications and HHS transactions, linked papers, publication years and nearby NIH transactions. | 4.3 MiB |
| [r01-2019-v1](locks/r01-2019-v1.json) | The same selection for FY2019. Both years use the expanded Treasury reader and follow publications through 2025. | 4.0 MiB |

`just verify-marts` needs `stats-v1`, `biliary-v1` and the two grant versions. It checks the 41 published PubMed summary rows, both grant cohorts, adjacent-year comparisons, all 827 forecasts, the two review lists and their scores. Those four versions used 28,147,712 bytes in the first build.

`just verify-queries` needs the five PubMed versions. It compares the output columns and all 1,695 rows of 17 queries against the original native databases' recorded results. Tied row order can vary. Duplicates count. All seven versions together used 59,117,568 bytes across 11 unique DuckDB files, excluding receipts. Physical sizes can vary.

Use [the full PubMed inputs](../pubmed/) to reparse intervals, change the screen or search all abstracts. Use [the funding warehouse](../funding/) to trace arbitrary grants or papers. The small ledgers preserve the other projects associated with a paper for the shared-credit calculation. They cannot answer questions about unrelated projects.

## Build or move a version

After installing the locked environment, use existing local inputs. Set `PUBMED_ROOT` to the directory containing the [native PubMed files](../pubmed/) and `FUNDING` to the directory containing the [checked Parquet files and year extracts](../funding/). Run only the builds you need.

```bash
export MARTS="$PWD/.local/marts"
for name in stats-v1 biliary-v1 intervals-v1 cited-v1 corrections-v1; do
    just build-mart "$name" "$MARTS" "$PUBMED_ROOT"
done
for name in r01-2016-v1 r01-2019-v1; do
    just build-mart "$name" "$MARTS" "$FUNDING"
done
just build-mart stats-v1 "$MARTS"
```

The last command verifies a warm cache without a source path. For a second machine, `just mart-files stats-v1` prints the exact relative paths. Preserve both the database and its receipt. This example copies one version from a mounted private directory to a new private location.

```bash
just mart-files stats-v1 | rsync -a --files-from=- "$SOURCE_MARTS/" "$MARTS/"
uv run --locked python -m data.marts check stats-v1 "$MARTS"
```

## What triggers a rebuild

The [builder](build.py) uses Python's topological sort. Each node receives the local sources it declares and its direct parents as read-only attachments. The node writes ordinary tables into a new DuckDB file. It closes and reopens the file, verifies its contents and publishes the file and receipt together by renaming a staging directory.

For example, [awards](../funding/awards.sql) selects projects and actions. [Papers](../funding/papers.sql) and [neighboring years](../funding/neighbors.sql) independently depend on those awards. Changing a publication-year extract rebuilds only the papers branch. Changing the awards SQL invalidates both children. Editing a study report does neither.

The object key includes source identities, the reader digest, projection SQL, DuckDB version, format and direct parent keys. Each private receipt includes the file size and SHA-256. The [reader](./__init__.py) checks both before attachment. Rebuilding identical tables can produce different file bytes. The public lock therefore compares column names and types, row counts and a digest of sorted row hashes, including nulls and duplicates. Keep the source warehouse or a backup. A digest cannot restore a missing file.

## Evolve the warehouse

1. Keep new study logic with its study. For reusable inputs, add a [PubMed recipe](../pubmed/marts.py) or [funding recipe](../funding/marts.py). Put every source and reader dependency in the appropriate node. Update the format for incompatible changes to shared materialization semantics.
2. Draft a new name. The draft stays under `mart-drafts/` in private storage. Only promote a reviewed aggregate lock into [locks/](locks/) after checking the source, populations, outputs and reuse. Never edit an older lock.

```bash
uv run --locked python -m data.marts draft stats-v2 "$MARTS" "$PUBMED_ROOT"
uv run --locked python -m data.marts draft r01-2016-v2 "$MARTS" "$FUNDING" \
    --lookup research/grant-traces/fy2016-v1.json
```

3. For a changed query, review its population and compare against the native input. For example, `uv run --locked python -m research.queries "$PUBMED_ROOT" --reference statistical-checks` prints the full-input checksums for the registered searches. Keep the old mapping. For a new `queries-v2.json`, use `--version v2` with the reference command, then `just verify-queries "$MARTS" v2`. Use `just study-sql PATH_TO_SQL "$MARTS" v2` to select that list. The default remains `v1`.
4. Check the prior [Git release](../../releases/) and the new tables. A changed reader cannot rebuild an old name under a new recipe. Use the [pinned Git tree for a historical rebuild](../../releases/#rebuild-an-old-warehouse-version). Existing files remain queryable from the matching lock independently of the current builder.

For an offline test without private collections, run `uv run --locked python -m pytest -q data/marts data/funding/test_marts.py data/pubmed/tests/test_demo.py research/test_queries.py`. The tests include invented XML and funding ZIPs, cached and cold builds, partial files, changed dependencies and an edited population filter.
