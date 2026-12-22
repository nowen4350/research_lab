# Do the GPUs actually enter service?

**Some operators document complete deployments, and we can see delays in others. The global fraction of NVIDIA GPUs installed or working is unknown.** Product revenue, a physical rack, a customer contract and measured application work are different observations.

## From receipt to an actual training run

E2E Networks in Chennai reported having **1,024 NVIDIA B200s by January 16**. Its full first cluster came online in May. At least **105 calendar days** separate those milestones, even taking January 16 as receipt and May 1 as first service. We can identify a delay in bringing the cluster into service without knowing when each GPU was installed.

| Evidence in 2026 | First cluster |
|---|---|
| [January 16 call, p. 6 of PDF](https://nsearchives.nseindia.com/corporate/E2E_19012026171627_Transcript_Combined.pdf#page=6) | Management reported receipt, deployment underway and a goal of completion that fiscal quarter, ending March 31. |
| [April 20 call, pp. 4, 6–7](https://nsearchives.nseindia.com/corporate/E2E_22042026154021_EC_Transcript_2.pdf#page=4) | The first 1,024 were still targeted for mid-May. Management discussed component delays in general. It did not identify a single missing part or attribute the delay to electricity. |
| [May 29 stock exchange filing](https://nsearchives.nseindia.com/corporate/E2E_29052026151632_E2E_NVIDIAB200.pdf) | The company announced that its B200 cluster was live. The release gives no GPU count. |
| [Engineering report, October 28](https://www.e2enetworks.com/blog/nvidia-b200-cluster-validation-benchmarks) | The team dated entry into service to May. It reported running a training benchmark across all 128 eight-GPU nodes during acceptance testing. |
| [November investor presentation, p. 13](https://nsearchives.nseindia.com/corporate/E2E_26112026184132_Signed_Kotak_Investor_Presentation.pdf#page=13) | The company listed 1,024 B200s as live and additional units as planned. The [December 17 announcement](https://nsearchives.nseindia.com/corporate/E2E_17122026153059_Press_Release_B200.pdf#page=2) concerns a second cluster. It shares capacity across three platforms. Count that cluster once. |

Matching the cluster description, chronology and counts puts full service between May 1 and May 29, **31 to 59 calendar days past quarter end**. The exact receipt date could be earlier. Neither a partial installation date nor a continuous utilization rate follows. The benchmark shows reported operation on one workload. The counts come from the same company and we cannot independently match serial numbers. The [calculation](buildout.py) checks the [reviewed engineering account](references.json) against the [filing extracts](build-inputs.json). The [graph](components.json) independently checks the arithmetic from node counts.

## Power before customer acceptance

Axe Compute's 2,304 B300 GPUs appear in three disclosures with the same configuration. The [component graph](components.json) reconciles 288 Supermicro NVL8 servers with eight GPUs each.

| 2026 observation | What it establishes |
|---|---|
| [September 30 quarter end](https://www.sec.gov/Archives/edgar/data/1446159/000117184326007507/agpu20260930_10q.htm) | Axe acquired the entity holding the cluster that day and reported the cluster as construction in progress, outside service at quarter end. |
| [November 17 business update](https://investors.axecompute.com/news-releases/news-release-details/axe-compute-inc-reports-third-quarter-2026-financial-results-and) | Energized and provisioned. Customer acceptance was underway, with deployment targeted for Q4. |
| [December 2 announcement](https://www.globenewswire.com/news-release/2026/12/02/3413895/0/en/axe-compute-s-2-304-gpu-nvidia-b300-ai-factory-in-georgia-is-live-and-generating-revenue-under-352-6-million-five-year-contract.html) | Acceptance completed, all 288 servers in production and revenue started. The operator reports meeting the Q4 goal. |

An investor reading only the acquisition would be early. Someone reading only the progress report might wrongly treat the whole cluster as stranded. The release dates bracket a reporting transition. They do not identify the factory shipment date, physical rack installation date or exact number of days spent waiting. No cause such as a power shortage can be inferred.

## Other delivery checks

These are selected disclosures through December 22, 2026. They favor operators willing to name projects and report progress. Never pool the rows into a completion rate.

| Operator and metric | Prior statement | Outcome |
|---|---|---|
| Nebius, active power in 2025 | [100 MW by year end](https://assets.nebius.com/assets/7f8a9169-0d2b-469d-87e7-44342ea7fcd2/SHLQ3%20%284%29.pdf#page=5), separately 220 MW connected | [About 170 MW active](https://assets.nebius.com/assets/85571bd2-050b-468c-954c-42e9d24e4cd2/Letter%20to%20Shareholders%20Q4%202025.pdf#page=5). Exceeded the active target. Its definition concerns IT consumption. |
| CoreWeave, active power in 2026 | [Over 1.7 GW by year end](https://s205.q4cdn.com/133937190/files/doc_financials/2025/q4/CORRECTED-TRANSCRIPT-CoreWeave-Inc-CRWV-US-Q4-2025-Earnings-Call-26-February-2026-5-00-PM-ET.pdf#page=8) | [Over 1.7 GW by Q3](https://investors.coreweave.com/news/news-details/2026/CoreWeave-Reports-Strong-Third-Quarter-2026-Results/default.aspx). Reached that threshold early. The newer 1.85 GW target is still open. Over 4.6 GW contracted includes future capacity. |
| Oracle, Abilene | [42% delivered in June](https://blogs.oracle.com/ceo/from-the-q4-earnings-call), with delivery continuing in subsequent quarters | [December announcement](https://www.oracle.com/news/announcement/q2fy27-earnings-release-2026-12-14/) and [earnings call](https://www.fool.com/earnings/call-transcripts/2026/12/15/oracle-orcl-q2-2027-earnings-call-transcript/) report full delivery, 455,000 GB200s and 832 MW of IT load. Management called it early. The developer's [mid-2026 construction schedule](https://www.crusoe.ai/resources/newsroom/crusoe-expands-ai-data-center-campus-in-abilene-to-1-2-gigawatts) covered a different milestone. |
| HIVE, 504 B200 GPUs | [Expected online by March 31, 2026](https://www.hivedigitaltechnologies.com/news/hives-buzz-signs-30-million-in-ai-cloud-contracts-accelerating-global-hpc-tier-iii-data-center-expansion/) | [Operational in May](https://www.sec.gov/Archives/edgar/data/1720424/000106299326005842/form10q.htm). Missed the original quarter. Hardware receipt date unknown. |
| TeraWulf CB-3, 42 MW | [Q1 release](https://investors.terawulf.com/news-events/press-releases/detail/140/terawulf-reports-first-quarter-2026-results) mentioned May capacity | [Partial lease commencement by June 30](https://www.sec.gov/Archives/edgar/data/1083301/000108330126000166/wulf-20260630.htm), [completion in early July](https://investors.terawulf.com/news-events/press-releases/detail/144/terawulf-reports-second-quarter-2026-results). We could not verify a May first delivery. |
| TeraWulf CB-4 and CB-5 | [Delivery and rent expected in 2026](https://investors.terawulf.com/news-events/press-releases/detail/140/terawulf-reports-first-quarter-2026-results) | [December 16 update](https://investors.terawulf.com/news-events/press-releases/detail/151/terawulf-delivers-168-mw-ai-data-center-at-lake-mariner-increasing-average-annual-run-rate-lease-revenue-to-approximately-500-million) confirmed all four CB-4 halls earning revenue, 168 MW after a revision from 162. CB-5 guidance moved to Q1 2027. This is a revised expectation, with no final outcome yet. |

## Why the worldwide share is unidentified

[NVIDIA's FY2026 filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm) recognizes product revenue when control passes to customers. A reported purchase can also combine orders and installations, as in [IREN's December 2025 filing](https://www.sec.gov/Archives/edgar/data/1878848/000187884826000015/iren-20251231.htm). Neither provides a matched, worldwide commissioning register.

For one closed cohort, assume no transfers or retirements, full counts of shipped and active devices and a hard limit on compatible slots. Then

`active ≤ installed ≤ min(shipped, slots)`.

Every integer in that interval works. Assign the remainder of shipments to waiting and the excess installed over active to idle. [Lean](../../proofs/ResearchLab/Economics/Buffer.lean) proves both directions in `ResearchLab.Economics.partial_count_iff`. In the [study example](../../proofs/Studies/DataCenters.lean) `possible_installations`, 100 shipped, 90 slots and 60 active allow **31 different installation counts**, from 60 through 90. [Tests](test_buildout.py) enumerate those counts. The public figures lack even these aligned denominators.

### What a normal lag could look like

[Epoch AI's estimates](https://epoch.ai/data/ai-chip-sales-documentation/methodology) use revenue, product mix and estimated prices, with calendar-quarter interpolation. Our [December snapshot](sales-files.json) contains 176 rows across manufacturers. For NVIDIA we keep 55 complete model-quarter observations for eight flagship model labels, excluding four incomplete 2026 Q4 rows. The [sum of point estimates](build-inputs.json) is 15.14 million units from 2022 Q1 through 2026 Q3, across all geographies. It is neither a census nor a count of surviving GPUs. We do not sum percentiles.

Focus on the 5.88 million estimated sales in the year ending September 30, 2026. Spread each quarter's sales uniformly over its own days. Assume every sale eventually activates after a fixed lag. How many of **that year's** units would still be awaiting activation on the last day?

| Assumed lag from sale | Awaiting activation | Share of year's estimated flow |
|---|---:|---:|
| Immediate | 0 | 0% |
| 14 days | 271,000 | 4.6% |
| 30 days | 581,000 | 9.9% |
| 90 days | 1,742,000 | 29.6% |
| 180 days | 3,306,000 | 56.2% |

These are counterfactuals. The count includes normal integration and transit. A [Lenovo and Corvex case](https://www.lenovo.com/us/en/case-studies-customer-success-stories/corvex/) reports two weeks **from hardware arrival** to operation. We have no measured industry distribution from sale to service. The chips' summed design power in the last year of sales is 8.06 GW, before hosts, networking or cooling. It says little about metered consumption or geographic demand.

### Even a deployed unit may be idle

[Bitdeer, September 2026](https://ir.bitdeer.com/node/9961/pdf#page=1) reports 4,328 deployed, 4,007 under external subscription and 95% utilization. [Footnote 8](https://ir.bitdeer.com/node/9961/pdf#page=3) counts internal plus external orders on the last day divided by deployed GPUs. An order need not be running. In an [H100 measurement study, p. 15](https://arxiv.org/pdf/2604.07345#page=15), average idle draw was 72.5 W per GPU and mean peak during an HPL stress test was 696 W. Those values describe that system and workload. We do not extrapolate them to Blackwell.

The discriminating evidence would be a dated series for the same hardware cohorts from receipt through rack installation, powered testing, acceptance, external and internal allocation, and actual job-hours. Keep transfers, replacements and retirement explicit. Count unfinished cohorts as still at risk of delay. See [sources](sources.md) and [replay](README.md#replay).
