# Which companies and inputs supply an AI coding service?

**Claude Code can send work to Amazon Bedrock. Which machine answered remains open.** AWS documents 64 Trainium2 chips per UltraServer. A separate coding experiment reports **334–1,021 GPU joules per attempt** across six benchmark means.

## Where the trace stops

| Public record | What it establishes |
| --- | --- |
| [AWS setup, 4 June 2025](https://aws.amazon.com/blogs/machine-learning/supercharge-your-development-with-claude-code-and-amazon-bedrock-prompt-caching/) · `cc_code` | In the Sonnet 4 setup section, Anthropic’s Claude Code selects Bedrock and the US profile `us.anthropic.claude-sonnet-4-20250514-v1:0`. A second setting selects Haiku for small tasks. Follow only the main model in this example. |
| [Amazon update, 29 October 2025](https://www.aboutamazon.com/news/aws/aws-project-rainier-ai-trainium-chips-compute-cluster) · `cc_rainier` | AWS reports Anthropic workloads on Project Rainier. Its UltraServer combines four servers with 16 AWS-designed Trainium2 chips each. The cooling discussion identifies St. Joseph County, Indiana as one of several sites. |
| [Anthropic agreement report, 20 April 2026](https://www.anthropic.com/news/anthropic-amazon-compute) · `cc_agreement` | Anthropic names AWS as primary cloud provider and reports over a million Trainium2 chips across Claude training and serving. The agreement with Amazon covers up to 5 GW of new capacity. Neither figure measures Bedrock inference load. |

The configuration predates the Rainier update. The later fleet disclosure cannot locate the example or establish the share of Sonnet 4 calls routed to Rainier. A company path through AWS supplies no request identifier.

## Installation and electricity

[Indiana Michigan Power, 19 February 2025](https://www.indianamichiganpower.com/company/news/view?releaseID=10036) (`cc_utility`) locates AWS’s 2024 $11 billion announcement near New Carlisle. [Indiana order 46097](https://iurc.portal.in.gov/_entity/sharepointdocumentlocation/2b48cf93-d9ee-ef11-be20-001dd80b8c52/bb9c6bba-fd52-45ad-8e64-a444aef13c39?file=ord_46097_021925.pdf) (`cc_order`, PDF pp. 7, 12–13, 31, 49, 52) places the matching project in St. Joseph County. The commission approved a modified tariff settlement involving **Amazon Data Services, Inc.** and **Indiana Michigan Power Company**. The single-site 70 MW and aggregated 150 MW tests concern contract capacity. Site consumption, generating plant and hourly mix remain unknown.

[NRMCA’s 2025 project credits](https://www.concreteinnovations.com/2025winners/new-carlisle-data-center-campus) (`cc_concrete`, Description and Evidence) name Concrete Strategies as concrete contractor and Ozinga as material supplier and developer of CarbonSense Cement at AWS New Carlisle. The common project description cannot identify which building housed a particular server. Keep construction separate from recurring [delivered electricity](../data-centers/materials.md#from-equipment-to-the-electricity-meter).

## A coding comparison

[Solovyeva and Castor, 5 February 2026](https://arxiv.org/pdf/2602.05712v1#page=5) (`cc_coding`, pp. 4–6, Tables 1 and 3) sampled power at 10 Hz with pyNVML on an NVIDIA A10, 24 GB. We took both Qwen2.5-Coder sizes and all three HumanEval generation settings. The denominator is one inference, including prefill and decoding. Pass@1 measures first attempts passing the tests. The first two settings cap output at 300 tokens. The reasoning prompt allows 2,000.

| Prompt | Mean output tokens, 3B / 7B | GPU J per attempt, mean ± SD, 3B / 7B | Pass@1 %, 3B / 7B | GPU kWh per 1,000 attempts, 3B / 7B |
| --- | ---: | ---: | ---: | ---: |
| Zero examples | 260 / 107 | 1,021 ± 229 / 575 ± 391 | 63 / 69 | 0.284 / 0.160 |
| Two examples | 241 / 97 | 1,000 ± 376 / 541 ± 456 | 65 / 69 | 0.278 / 0.150 |
| Zero examples with reasoning | 82 / 107 | 334 ± 230 / 576 ± 421 | 69 / 74 | 0.093 / 0.160 |

**The smaller model used more energy twice and less once.** Even with 137 mean input tokens for both plain prompts, output lengths differ. Model size alone misses the ordering. The benchmark starts with 164 tasks. Section 6 reports outlier removal without retained counts by cell. The authors’ replication link returned HTTP 401. We reproduce rounded table values, with no paired uncertainty estimate.

For a controlled change from zero model calls to 1,000 at the same mix within each row, multiply mean joules by 1,000 and divide by 3,600,000. This adds GPU energy only. It excludes host, cooling, tool execution, training and displaced human work. These means give no bound on a Claude Code session or on energy per accepted patch. To test transfer, run a fixed public coding suite with provider-reported routing, batch occupancy, cache hits, retries, pass counts and simultaneous GPU and site meters.

## Replay

[Records](cloudchain.json) use [production graph](product_graph.py) edge order and share three endpoints with [data center components](../data-centers/components.json). Only the two design links carry counts. The two unresolved pairs stay outside `edges`. For each `cc_NAME` see the dated `NAME` file in the [ledger](cloudchain-files.json), including the exploratory lab-papers search. [Dependencies](../../frontier/lineage/cloudchain.json).

```sh
export PYTHONPATH=. UV_OFFLINE=1
uv run --locked --offline python research/production-graph/cloudchain.py
uv run --locked --offline python -m pytest -q research/production-graph/test_cloudchain.py
uv run --locked --offline python research/production-graph/cloudchain.py --root .local
```

Only the last command needs the seven files in `.local/cloudchain/v1/`. It verifies lengths, hashes and text anchors, checks the main profile, server configuration and tariff thresholds, and extracts the six comparisons. Company roles are reviewed readings.

[Release workpaths-v1](../../releases/workpaths-v1.json) pins the code and inputs. Run `just replay workpaths-v1 cloudchain`, `just replay workpaths-v1 workpaths-data` and `just replay workpaths-v1 knowledge`.
