# Can two product records yield a physical recipe?

Yes for this example. The [US Life Cycle Inventory](https://www.lcacommons.gov/lca-collaboration/National_Renewable_Energy_Laboratory/USLCI_Database_Public) models one foot of six-inch concrete pipe as 20 lb of pipe production. A second process supplies that flow in batches of 1,000 lb. Matching both flow and unit identifiers and multiplying by 0.02 yields 13 inputs per foot, including 2.352 lb of Portland cement, 12.222 lb of sand and gravel, 4.294 lb of crushed stone, 0.46724 US gallons of water and 0.14564 kWh of electricity.

This is a process model. Water and fuel can be consumed during production. The finished product need not contain them. The records do not identify a supplier. The example selects one upstream process. A larger graph should keep alternatives separate, including geography, vintage, output basis, coproducts and uncertainty. A useful next test is how many input flows have zero, one or several compatible producers.

## Inventory coverage

The [USLCI snapshot](../../data/collections/uslci-v1.json) includes 1,408 unit processes, 26 aggregated results, 5,708 flows, 153 units and 79,831 exchanges. A flow can represent a product, waste or an environmental exchange. The source archive preserves additional metadata and formulas. Use the stored amounts for this snapshot only.

```sh
just collections sql --collection uslci-v1 < research/material-paths/providers.sql
```

[Candidate counts](providers.sql) use 5,588 positive, non-reference product inputs to unit processes, excluding avoided flows. Match a different unit process's positive reference output with the same flow and property. Count once per input even when producers overlap.

| Unit rule | No candidate | One | Several | Matched default provider |
| --- | ---: | ---: | ---: | ---: |
| Same unit ID | 2,547 | 2,245 | 796 | 2,984 |
| Same unit group | 1,741 | 2,649 | 1,198 | 3,786 |

Of 4,541 inputs naming a default provider, 3,786 matched that provider under the broader rule. Check geography, time and technology before selecting a process. The query counts compatible units without adding quantities. Convert within a group using the input factor divided by the output factor. These links describe model alternatives. They do not identify individual firms.

## Replay

The [warehouse query](pipe_inventory.sql) reproduces all 13 names, quantities and units from the two-record query exactly. Run it offline after building uslci-v1.

```sh
just collections sql --collection uslci-v1 < research/material-paths/pipe_inventory.sql
```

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

## How much of a graph can we actually build?

[Product pairs](product_edges.sql) connect positive product inputs to positive reference products within a unit process, excluding avoided flows. Across 1,320 processes this gives 4,973 distinct input–process–output triples including 34 with identical input and output IDs. Dropping the process dimension leaves **4,125 directed product pairs** from 1,001 inputs to 786 outputs. Purchased energy or transport can support production without entering the physical product.

[Process pairs](process_edges.sql) instead connect a compatible producer to a consuming process. Under the same unit-group rule as above, 16,361 candidate links reduce to 13,240 directed pairs spanning 487 product flows. Restricting to compatible providers named by the inventory leaves 3,786 links, 3,552 pairs and 485 product flows. These refer to modeled processes. Several processes can describe similar operations.

### What does Boeing do and where?

The [2025 patent partition](../../data/collections/patents-v1.json) has 176 rows with Boeing in the applicant field. Zero USLCI process names or descriptions contain Boeing. Patents are leads for technical vocabulary. They do not establish a production site.

The first [company claims](site-claims.json) preserve geographic scope. [Boeing South Carolina](https://www.boeing.com/company/global-presence/united-states/south-carolina) describes the 787 composite sequence from storage through automated fiber placement, autoclave curing and fuselage assembly. The [North Charleston description](https://jobs.boeing.com/en/manufacturing-jobs-north-charleston) places major section assembly, final assembly and delivery there. Keep broader steps at regional scope. The sequences omit intermediate operations and imply no specific supplier, quantity, exclusive capability or match to a USLCI process.

Replay on the PN51 from the repository root.

```sh
for query in product_edges process_edges; do
  just collections sql --root .local/source-cache --collection uslci-v1 < "research/material-paths/$query.sql"
done
just collections sql --root .local/source-cache --collection uslci-v1 --attach ip=patents-v1 -c "
SELECT (SELECT count(*) FROM base.processes WHERE name ILIKE '%boeing%' OR description ILIKE '%boeing%') AS processes,
       (SELECT count(*) FROM ip.patents WHERE applicant ILIKE '%boeing%') AS applicants"
```
