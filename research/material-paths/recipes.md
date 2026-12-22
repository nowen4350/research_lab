# Can two product records yield a physical recipe?

Yes for this example. The [US Life Cycle Inventory](https://www.lcacommons.gov/lca-collaboration/National_Renewable_Energy_Laboratory/USLCI_Database_Public) models one foot of six-inch concrete pipe as 20 lb of pipe production. A second process supplies that flow in batches of 1,000 lb. Matching both flow and unit identifiers and multiplying by 0.02 yields 13 inputs per foot, including 2.352 lb of Portland cement, 12.222 lb of sand and gravel, 4.294 lb of crushed stone, 0.46724 US gallons of water and 0.14564 kWh of electricity.

This is a process model. Water and fuel can be consumed during production. The finished product need not contain them. The records do not identify a supplier. The example selects one upstream process. A larger graph should keep alternatives separate, including geography, vintage, output basis, coproducts and uncertainty. A useful next test is how many input flows have zero, one or several compatible producers.

## Replay

From the repository root, use the two private records and [DuckDB SQL](pipe.sql).

```sh
(cd .local/enduses && python -c 'import duckdb; duckdb.sql(open("../../research/material-paths/pipe.sql").read()).show()')
```

For a live refresh in an empty scratch directory, use the public demo access in the [Federal LCA Commons guide](https://www.lcacommons.gov/lca-commons-api-guide). Check versions before comparing.

```sh
base=https://api.nal.usda.gov/FederalLCACommonsapi/browse/National_Renewable_Energy_Laboratory/USLCI_Database_Public/PROCESS
curl -fsS "$base/c3aa19a5-68de-30df-8e6a-150e62f4e25f?api_key=DEMO_KEY" -o pipe.json
curl -fsS "$base/1b3e0fa2-3e38-3474-a5d6-6dd3e3452395?api_key=DEMO_KEY" -o upstream.json
sha256sum pipe.json upstream.json
```

| File | Version | SHA-256 |
| --- | --- | --- |
| pipe.json | 00.01.007 | 41248e1ff0ce6d2b7887d5d7080d4635481f490265e89e5d4ffcd3f2a9fb4db1 |
| upstream.json | 00.01.019 | 81af63ff8520e8b729c20fdb8a2563d86be34b5bfb32fdcae9a8c27cbeac3912 |

Discovery on the local PubMed and arXiv abstract index with `python -m papers search '"bill of materials" "life cycle"' --scope abstract --limit 3` found eight hits including [PMID 34017158](https://pubmed.ncbi.nlm.nih.gov/34017158/). The numeric evidence comes directly from the two USLCI records.
