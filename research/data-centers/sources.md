# Evidence and search notes

The study uses three evidence types. Reported observations come from filings, meter statistics or project inventories. Estimates include both industry forecasts and revenue-based hardware counts. The [supply](energy.md), [storage](hourly.md) and [rack](materials.md) scenarios answer conditional questions. Of the completed comparisons, only the [generator test](schedule.md) froze a forecast before viewing the held-out statuses.

## Literature first

Our local PubMed snapshot `full-pubmed26n1767-e21942ab6af869c6` from the US National Library of Medicine has 41,559,710 records, 41,516,227 titles and 29,746,049 abstracts. Search title and abstract, no date filter, newest first. The electricity query found 33 records, with the newest 30 inspected as leads. The copper query returned six and did not supply a suitable complete building inventory.

```sh
python -m papers --json search '"data center*" electricity' --source pubmed --scope abstract --limit 30
python -m papers --json search '"data center*" "copper"' --source pubmed --scope abstract --limit 30
```

Leads included [flexible demand](https://pubmed.ncbi.nlm.nih.gov/42491471/), [retirement timing](https://pubmed.ncbi.nlm.nih.gov/42856408/) and [reporting boundaries](https://pubmed.ncbi.nlm.nih.gov/41244593/). We did not infer a representative prevalence from keyword hits.

The [arXiv Markdown snapshot](https://huggingface.co/datasets/ragarwal/arxiv-markdown/tree/64afbfa92b18789ab91e5f6cb84543202187d49a) is a selected subject collection. Our [title and abstract filter](paper-query.sql) matched 893 of 1,730,536 rows across 869 Parquet shards. It includes unrelated articles. Four locally retrieved texts supplied checks or context, chosen by relevance to measurement, scheduling and power. We did not pool estimates from different generations of hardware.

| Paper | Use |
|---|---|
| [2604.07345](https://arxiv.org/pdf/2604.07345#page=15) | H100 idle and benchmark power, checked against the paper. Neither figure determines the layout model's load factor. |
| [2604.10769](https://arxiv.org/abs/2604.10769) | Distinguish workload-driven ramps from total site demand. |
| [1901.05758](https://arxiv.org/abs/1901.05758) | Scheduling and resource use inside a cluster. |
| [2606.20374](https://arxiv.org/abs/2606.20374) | Why job traces add evidence beyond allocation. |

Run `just verify-datacenter-papers "$MARKDOWN_ROOT"` against the selected version, where the directory contains `papers/*/*/*.parquet`. The [check](paper_check.py) verifies counts and [four full-text digests](reading.json) without returning individual hit lists. The research conclusions do not depend on the other query matches.

## External records

The local texts did not supply current commissioning records, complete material-ledger data or observations from the US grid. We checked those against operator disclosures, equipment manuals, the Irish CSO, ERCOT, US EIA, Berkeley Lab and industry publications. The [replay table](README.md#replay) links the hashes for the 49 original inputs. Each analysis cites its own records and states how the measures differ.

Some figures have only manual source verification, including the [S&P estimates, E2E engineering report and Oracle call](references.json), the dated [Axe Compute disclosures](projects.md#power-before-customer-acceptance), statements of guidance, and the drawing of the [component graph](components.json). The source digests in the numerical replays cover only the files named in their manifests. A replay checks reproducibility, not the accuracy of a company's statements. Public filings may change, and a company's announcement can lag physical completion.

These examples select unusually transparent reporters, span multiple countries and use different definitions of delivery. There is no common denominator for a global project success rate. A follow-up needs consecutive cohorts before outcomes, preserved original guidance and explicit censoring at the observation date.

## Gas turbines and project timing

On the same arXiv snapshot, [search](turbine-query.sql) for gas turbine, gas-fired, combined-cycle or gas plant terms alongside data centers, manufacturing, supply chains, lead times or resource adequacy. The title and abstract query without a date filter matched 17 of 1,730,536 records. Three papers were selected for their links to the question. [Onsite generation scenarios](https://arxiv.org/abs/2608.08170) compare technologies, [microgrid storage](https://arxiv.org/abs/2609.19342) models outages and [turbine fatigue](https://arxiv.org/abs/2605.01173) concerns fluctuations. None establishes US turbine deliveries or commissioning dates. The [inventory analysis](turbines.md) therefore uses producer and operator records.

Run `just verify-capacity-2027-papers "$MARKDOWN_ROOT"` to verify all 869 shards, the match count and [three full-text digests](turbine-reading.json). The snapshot has limited coverage of industrial engineering and utility planning. These searches document discovery only.
