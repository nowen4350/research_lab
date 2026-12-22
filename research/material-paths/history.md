# What did the single-year patent screen miss?

The [original pilot](capabilities.md) found no Boeing layup titles and no Airbus drilling titles despite published accounts of those activities. The earlier partitions of the same mirror contain **20 Boeing layup matches and three Airbus drilling matches**. This was a targeted follow-up to two known misses. A company-wide mention cannot locate a process at a plant.

Application 17/457,387 concerns automated fiber placement with multiple heads. Application 18/645,835 concerns accuracy checks for a drilling robot. A title review found repeated Boeing titles under different IDs, including 17/532,028 and 63/168,529. The 20 records include 18 distinct titles.

| Filing partition | Applications | The Boeing Company | Selected Airbus names | Hexcel Composites Limited |
| --- | ---: | ---: | ---: | ---: |
| 2021 | 620,030 | 1,269 | 340 | 5 |
| 2022 | 620,331 | 865 | 417 | 4 |
| 2023 | 618,420 | 951 | 432 | 1 |
| 2024 | 567,164 | 760 | 461 | 1 |
| 2025 | 280,574 | 174 | 279 | 3 |
| Total | 2,706,519 | 4,019 | 1,929 | 14 |

Across the five partitions the [replay](history.py) found distinct IDs on every row and 217,505 normalized first-applicant labels. The 2025 partition has far fewer records. Publication lag, coverage of the mirror, name changes and missing first applicants make an annual trend unreliable. A single family can generate multiple filings. The year is the mirror's filing field, which can differ from international filing and priority dates.

The [results](history.json) use the same named groups and eight title patterns as the earlier pilot. SQL applies case-insensitive RE2 to the titles. A filing contributes once per matching topic. The named groups are hand-curated reading lists, with no inferred parent relationships. The list omits some Airbus entities and excludes the two Aurora subsidiary records from Boeing.

## Replay

The [public mirror](https://huggingface.co/datasets/trentmkelly/uspto-patent-data/tree/08e7fdf7ec5fe0f21a022f3d83434f0f4a91092c/data) supplies 245 earlier Parquet shards totaling 4,455,634,650 bytes. [Lengths and SHA-256 values](history-parts.json) come from the pinned revision's LFS metadata. Keep these compressed files under the private root. The [2025 collection](../../data/collections/patents-v1.json) stays unchanged.

On the PN51 use the existing Python environment from the repository root. The first command verifies cached parts. For explicit acquisition append `--fetch` to it. The downloader accepts only absent shards and refuses to replace a changed file.

```sh
PYTHONPATH=. python research/material-paths/history_files.py .local/patents-history
PYTHONPATH=. python research/material-paths/history.py .local --check
```

The root contains `patents-history/` and `source-cache/`. The second command verifies every historical input before projecting selected fields into an in-memory DuckDB session. The session exposes `history`, `portfolio` and `evidence` after `project` and `summarize`. The combined replay `just verify-footprint` also checks [address evidence](../company-evidence/places.md).
