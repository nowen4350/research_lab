# Data

## Warehouse layout

Start with the smallest input that answers the question. Run `just collections list` for the [versioned source catalog](collections/) or `just marts` for [published study tables](marts/).

| Layer | What belongs there |
| --- | --- |
| Source | A versioned group of upstream files, URLs and a reader. Use [collections](collections/#add-an-input) for bounded file downloads. The large literature and funding loaders below manage their own partitions and restart points. |
| Retained inputs | Compressed private objects, content hashes and a receipt written after verification. The Git lock identifies the exact release. A refresh produces a candidate that needs review. |
| Local build | Rebuildable DuckDB files and caches. A study can attach several read-only databases or materialize a smaller table when a scan becomes expensive. |
| Study | The question, version selection, SQL, tests and reviewed findings live with [the study](../research/). Promote reused transformations to a named mart. |

## Reuse a collection

For a one-off join, use `just collections sql --collection NAME --attach other=SECOND` and query `base` and `other`. For Python studies, use [cache.attach](collections/cache.py) on an existing connection. Pass the directory containing the built collections, the study's pinned lock and a lowercase SQL alias. The helper checks the cached release and opens it read-only. Study-specific views can stay in memory.

```python
import json
from pathlib import Path

from data import marts
from data.collections import cache

lock = json.loads(Path("data/collections/minerals-v1.json").read_bytes())
with marts.connect() as db:
    cache.attach(db, Path(".local/collections"), lock)
    print(db.sql("SELECT count(*) FROM base.minerals").fetchall())
```

## Sources and studies

| Source | Included here | How to use it |
| --- | --- | --- |
| [Versioned DuckDB inputs](marts/) | Small data marts for PubMed and grants, their dependencies and table checksums | `just marts` lists the available versions. `just study-sql research/statistical-checks/interval_counts.sql` uses the saved input for that query. |
| [PubMed](pubmed/) | A Python importer, DuckDB views, local materializations, optional R2 support, and a synthetic XML example | Run the offline demo or fetch a sample directly from NLM. |
| [arXiv](arxiv/) | Metadata conversion, citation counts, manifests and tools for a private Markdown archive | Search titles and abstracts, [read one paper](arxiv/markdown.md#read-one-paper) or [search the compressed collection offline](arxiv/markdown.md#search-the-markdown-offline). |
| [Environmental registries](registries/) | US, Canadian and Chinese facility and reporting data | Verify the private inputs and replay the [registry study](../research/company-evidence/registries.md). |
| [Research collections](collections/) | BEA, Census geography, business and trade, CDC, Medicare, FDA, PMC, OpenAlex, patent applications, trademarks, GLEIF, SEC filers, USGS minerals, detailed NAICS inputs, DOE materials, MSHA mine counts, DOT freight, NOAA storms, Defense contracts, subawards and DLA PUB LOG | Use `just collections build` to rebuild a private DuckDB database or refresh a single source. |
| [Supply chain](supply-chain/) | Three weighted shipment scenarios and the costs of two checks | Replay the scenarios with the [decision planner](../research/value-of-information/). |
| [Federal funding](funding/) | USAspending assistance archives, NIH projects and publication link tables | [Trace grants to papers](../research/grant-traces/) using exact project identifiers and year-specific signed obligations. |
| [NIST Clinical Decision Support](../research/question-search/) | Input hashes and a small loader for 2014–15 and the [2016 test](../research/question-search/transfer.md) | Keep summaries, eligibility IDs, judgments and predictions in a private run directory. Run `just verify-search` to check both comparisons offline. |
| [Many Labs 2](../research/replication/) | A pinned source, partition rules and aggregate scores for replication estimates | `just verify-replication` replays the frozen choices across 28 comparisons. |
| [NYC flights](../research/transit/) | A pinned source table reference, schedule split and decision rules for 2013 | `just verify-transit` scores 23 routes after checking the prediction digest. |
| [Trial registry](../research/early-warning/) | Search definition, snapshot digest and randomized arm counts | `just verify-trials` replays the saved 50-record screen. `just verify-policy` connects this to the 355 randomized biliary registrations in the [evidence study](../research/evidence-frontier/). |

Keep downloaded records and generated databases under `.local/` at the repository root or on a separate volume. Track the source, schema, recipe, and a small reproducible example here. Link each analysis that uses the data from [research](../research/).

The [patient record](../research/value-of-information/cases/patient.json) and [invoice rounding](../research/value-of-information/cases/rounding.json) examples belong to a single experiment and live alongside its code. All three decision examples are synthetic.
