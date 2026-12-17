# Data

| Source | Included here | How to use it |
| --- | --- | --- |
| [PubMed](pubmed/) | A Python importer, DuckDB views, local materializations, optional R2 support, and a synthetic XML example | Run the offline demo or fetch a sample directly from NLM. |
| [arXiv](arxiv/) | A pinned metadata archive, streaming Parquet conversion, optional private R2 copy and a reference manifest | Search titles and abstracts across math, computer science, physics and other fields with DuckDB. |
| [Supply chain](supply-chain/) | Three weighted shipment scenarios and the costs of two checks | Replay the scenarios with the [decision planner](../research/value-of-information/). |

Keep downloaded records and generated databases under `.local/` at the repository root or on a separate volume. Track the source, schema, recipe, and a small reproducible example here. Link each analysis that uses the data from [research](../research/).

The [patient record](../research/value-of-information/cases/patient.json) and [invoice rounding](../research/value-of-information/cases/rounding.json) examples belong to a single experiment and live alongside its code. All three decision examples are synthetic.
