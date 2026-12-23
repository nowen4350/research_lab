# How many GPUs actually reached a building?

**Three US clusters account for about 320,000 processors and 560 MW of compute capacity in one filing.** We can identify those installations. A separate, worldwide revenue calculation gives about 1.23 million GPU equivalents for a fiscal quarter under one set of assumptions. The records do not link the two cohorts. Dividing one count by the other would give a spurious installation rate.

This is an exploratory comparison through December 22, 2026. The test for a rollout is an operator statement that a specific cohort came online or was deployed. A stronger test for electricity use requires metered energy for the same cohort over dated service hours. None of the filings below supplies that pairing.

## What operators disclosed

[SpaceX's June 1 S-1/A](https://www.sec.gov/Archives/edgar/data/1181412/000162828026039276/spaceexplorationtechnologi.htm) describes these US clusters in its account of COLOSSUS construction. It reports compute power separately from power for facility operations. Divide the rounded compute MW by the associated processor count.

| Cluster reported online | NVIDIA processors | Compute MW | kW per processor | Reported build time |
|---|---:|---:|---:|---:|
| Colossus | 100,000 H100 | 130 | 1.30 | 122 days |
| Colossus II, first | 110,000 GB200 | 210 | 1.91 | 91 days |
| Colossus II, second | 110,000 GB300 | 220 | 2.00 | 64 days |

The filing describes the first build in a reused factory shell. The clocks do not begin at NVIDIA's revenue recognition date. The wider campus total of about 1 GW overlaps these clusters. We exclude that total and the announced next phase of at least 220,000 GB300 processors. Counts are cumulative as described in the filing. They do not measure new installations in one quarter.

- [ChronoScale's August 31 10-Q](https://www.sec.gov/Archives/edgar/data/1549084/000162828026065876/chrn-20260831.htm) reports 6,144 H100s deployed in Colorado, Minnesota and Utah. The company uses other operators' data centers. An operator inventory and a tenant inventory could count the same equipment twice.
- [Core Scientific's September 30 10-Q](https://www.sec.gov/Archives/edgar/data/1839341/000183934126000030/core-20260930.htm) shows leased customer power rising from 590 to 1,120 MW in three months. Billable customer power rose from 395 to 485 MW. The 635 MW gap includes work awaiting construction and commissioning. The ratio of those changes cannot measure chip installations. The company also reports 2,550 MW of gross utility capacity, a different measure again.
- [Axe's Georgia cohort](projects.md) illustrates another distinction. Power was available before customer acceptance. [NVIDIA's PORTS-Pike plan](https://blogs.nvidia.com/blog/securing-the-infrastructure-of-intelligence/) describes future deployment. Neither supplies a national denominator.

These are selected cases with public disclosures. Almost all of a site's facility rating can be spoken for before it has a live workload. Conversely, a GPU can go into an existing building. The [US construction estimate](construction.md) includes conventional computing, non-NVIDIA hardware and cooling. We assign no GPU share to the national openings.

## From quarterly sales to power

[NVIDIA's fiscal Q1 2027 10-Q](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000052/nvda-20260426.htm) puts the 91-day quarter between January 26 and April 26, 2026. Its [CFO commentary](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000051/q1fy27cfocommentary.htm) splits $75.2 billion of data center revenue into $60.4 billion of compute and $14.8 billion of networking under the previous reporting categories. The split does not disclose physical units, average GPU selling price, delivery country or acceptance.

We use the [archived Epoch series](sales-files.json) to approximate product mix and relative prices. Allocate calendar Q1 and Q2 estimates uniformly across their days and use 65/90 and 26/91 of each respectively. We exclude incomplete quarters. The result is 1.419 million modeled units, 1.920 GW of chip design power and $59.02 billion at the file's prices. [Epoch also uses NVIDIA revenue](https://epoch.ai/data/ai-chip-sales-documentation/methodology), so apparent agreement with the filing cannot validate the count independently.

We hold that mix fixed, use $25,000 for H100/H200, $37,000 for B200 and $43,000 for B300, and vary two unknowns. The first is the share of compute revenue attributable to these GPUs on a comparable price basis. The second is the price multiplier relative to the mix average of $41,599. Both are assumptions. Compute also includes other system components and services. Actual NVIDIA proceeds per GPU may differ substantially from a hardware price estimate.

1. **Equivalent GPUs** = $60.4 billion × attributable share ÷ adjusted average price.
2. **Compute GW** = units × 1.977 kW per GPU ÷ 1,000,000. The average weights the three reported cluster ratios by estimated units. We use H100 as a proxy for H100/H200, GB200 for B200 and GB300 for B300. These products and deployment configurations differ.
3. **Facility GW** = compute GW × 1.20. This assumes compute MW represents all IT load and a power usage effectiveness of 1.20. Include cooling only once.
4. **Annual TWh** = facility GW × 0.80 × 8,760 ÷ 1,000. The 80% assumption is average electrical draw relative to rated facility power. GPU busy time is a different measure.

| Attributable share | Price vs mix | Million units | Compute GW | Facility GW | Full year TWh |
|---:|---:|---:|---:|---:|---:|
| 70% | 1.2× | 0.85 | 1.67 | 2.01 | 14.1 |
| 85% | 1.0× | 1.23 | 2.44 | 2.93 | 20.5 |
| 100% | 1.0× | 1.45 | 2.87 | 3.44 | 24.1 |
| 100% | 0.8× | 1.81 | 3.59 | 4.31 | 30.2 |

These scenarios show sensitivity. The 85% row is illustrative and the endpoints have no confidence level. Under the same assumptions, 100,000 GB300s at 2.0 kW per processor imply 200 MW of compute, 240 MW of facility rating and 1.68 TWh a year.

For the 85% row, turn on each day's inferred sales after a fixed delay and hold power flat thereafter. Zero, 90 and 180 days give **16.50, 11.44 and 6.38 TWh in calendar 2026**. The full-year figure assumes all the equipment operates for 365 days. A 50% acceptance fraction halves electricity under proportional deployment. Replacements can retire old load. No number here is incremental US consumption.

## Power cross-checks

[NVIDIA's GB300 rack design](https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory-with-gb300-nvl72-dual-plane-networking-architecture.pdf#page=8) allows up to 142 kW for 72 GPUs, or 1.97 kW per GPU including other rack equipment. Rack limits and compute ratings differ in scope. Neither measures a year's kWh.

[Ardestani and colleagues](https://arxiv.org/pdf/2605.24461) describe about 83,000 GB200s in a 150 MW data center, or 1.81 kW of allocation per GPU. In Table 4 the same 150 MW supports 74,000 GPUs at a 1,200 W limit or 86,000 at 960 W. The authors report higher aggregate throughput at the lower cap. The allocation already includes other equipment. Applying the facility multiplier again would double count overhead. Differences from the SpaceX ratios are one reason the model should stay conditional.

The [local query](equipment-query.sql) searched titles and abstracts in all 869 shards of the [selected arXiv Markdown collection](sources.md#literature-first). We got 11 matches among 1,730,536 papers and used the one [pinned text](equipment-reading.json) that reports a deployment and a power budget. The query is narrow and includes a second branch for turbine timing. We used filings and manufacturer materials for the equipment calendar.

**Next check.** Follow a dated list of consecutive orders including delayed and abandoned projects. Require model, count, customer, shipment, powered date, acceptance and monthly metered MWh. Withhold the installation fraction until numerator and denominator cover the same orders. Keep the [plant schedule](power-gate.md) independent of the worldwide sales calculation.

[Reviewed figures](equipment-evidence.json) · [Mix and plant inputs](equipment-inputs.json) · [Calculator](gpu_power.py) · [All nine scenarios](gpu-power.json) · [Replay](README.md#equipment-replay)
