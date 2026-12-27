# Which country can actually put more robots to work?

**Giving the same AI to every factory does not identify a winner.** China's installed industrial robot fleet is 5.74 times the US fleet. The US has an estimated 5.78 times China's cumulative AI chip arrivals by equivalent compute at the same date. Which resource is scarce changes the ranking. Under one common local-control assumption, increasing shared compute efficiency gives a China lead, then a US lead, then another China lead. The country adding the most service can still have fewer active machines.

These are **potential simultaneous control slots** on existing machines. Industrial robots already have controllers. This thought experiment grants every unit eligibility for one new service. It says nothing about displacing conventional control or how much of either fleet would gain from it. A factory needs local power, connectivity and permission to use specific hardware. Gross chip arrivals cannot establish any of those.

[Quantities](chip-receipts.json) · [Counterfactuals](execution.json) · [A hardware-specific scheduling test](rondo.md) · [Checks](#checks)

## Two growing stocks

Use the [IFR operating stock series](fleets.md) and the December release of [Epoch AI’s chip estimates](https://epoch.ai/data/ai-chip-imports?tab=h100_equivalents&view=graph). Match the end of each calendar year. H100e is a unit of peak compute equivalent to one H100. The chip measure accumulates modeled arrivals from early 2022, so the first row omits prior chip stocks. Robot stock includes surviving older machines. Neither series measures ownership of a national industry or the productive value of the equipment.

| Year | China robots | US robots | China arrivals, million H100e | US arrivals, million H100e | US/China H100e per robot | Streams per H100e needed in China to match all US robots at 1% allocation |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 1,501,421 | 364,932 | 0.025 | 0.141 | 22.83 | 1,436.28 |
| 2023 | 1,755,132 | 381,964 | 0.198 | 0.764 | 17.71 | 192.71 |
| 2024 | 2,027,190 | 393,714 | 0.746 | 3.364 | 23.21 | 52.76 |
| 2025 | 2,344,856 | 408,467 | 2.037 | 11.781 | 33.19 | 20.05 |

The US relative compute advantage per machine widened after 2023. At the same time China needed progressively less efficiency to support as many new control streams as there were US robots. These are arithmetically compatible. The starting date of the arrivals series particularly inflates the early required rates. Do not extrapolate that decline or compare these cumulative arrivals to new robot installations.

### What arrived

[The customs model](https://epoch.ai/data/ai-chip-imports-documentation/methodology) estimates retained hardware, including corrections for re-exports and equipment assembled into exported servers. It allocates estimated chip-model supplies using adjusted geography, adds estimated domestic output in China and makes assumptions about shipments missing from direct records. An undeclared shipment missing on both sides cannot be observed. Retirements and subsequent relocation are not deducted. [The related sales estimates](https://epoch.ai/data/ai-chip-sales-documentation/methodology) also have uncertainty about chip specifications. The counts below are modeled by country, including domestic arrivals. They are not customs counts of identified processors.

| End 2025 | China | US | US/China per installed robot |
|---|---:|---:|---:|
| Million chip units | 3.779 | 12.135 | 18.43 |
| Million H100e | 2.037 | 11.781 | 33.19 |
| Summed nominal chip power, GW | 2.006 | 7.287 | 20.85 |

[Epoch’s H100e convention](https://epoch.ai/data/ai-chip-owners-documentation/faq) uses dense peak operations, with alternatives for chips that lack 8-bit support. Power estimates cover chip ratings. Idle time, hosts, cooling, usable bandwidth, software support and the load's own demands change the service provided. In 2025 the selected power totals include every class in these two countries. At 2026 Q2 the archive has unknown chip power for about 8,551 US and 138,000 Chinese units. The known subtotals for that later period are lower bounds.

[Epoch AI, Data on AI chip imports](https://epoch.ai/data/ai-chip-imports), [downloaded data](https://epoch.ai/data/ai_chip_trade/ai_chip_trade.zip), CC BY 4.0. The tables here select, regroup and compare two countries. The text examples in the methodology date to October. For end-June 2026 they give 19.764 million for the US and 2.637 million for China. The archived download gives 19.350 and 2.778 million. The [November and December revisions](https://epoch.ai/data/ai-chip-imports-documentation/changelog) changed assumptions about memory values in servers, shipment timing, Malaysia and allocation to China. The published examples are a different vintage. I have not inferred a unique contribution from each revision. The June comparison stays outside the year-end fleet test.

### Four different questions about control

The [US–China Net Assessment in AI Compute](https://arxiv.org/pdf/2612.07852#page=3) estimates end-2026 ratios for **US and allied production against China**, **installed in the US against China** and **used by US against Chinese companies**. Its headline ratios for these different populations are 73, 11 and 8. With a memory bandwidth measure they fall to 44, 6 and 5. Production by allies includes contributions outside the US. Remote access can separate company use from location. These are different definitions, units and dates from the arrivals calculation. The studies draw on related industry estimates. Their ratios are neither independent measurements nor stages to multiply together.

In the year-end arrival data, Chinese designs (the two Ascend groups and Siyuan 590) account for 1.385 million of China's chip units and 742,892 H100e, about 36.5% of compute. At 1% allocation, counting only those groups raises the required streams to 54.98 per H100e. This is an eligibility screen. Stopping new imports does not erase installed equipment, and a domestic designer may still rely on foreign inputs. A new-flow shock needs retirement dates, maintenance, spare parts, ownership and substitute capacity. See [the separate shipment model](exit.md).

## When computing and machines take turns limiting output

Let R be installed robots, k the fraction already able to obtain the new service locally, H the cumulative arrivals measure, a the fraction actually available to these users and q the concurrent machine streams per available equivalent. Assume no double counting between the local and shared resources. All remaining machines are eligible. All streams are fungible and can be supplied where needed.

```text
covered = min(R, kR + qaH)
added   = min((1−k)R, qaH)
```

The local share means machines completely independent of the measured shared pool for this task. Doing some steps locally on **every** robot could instead raise q. Allocation a includes survival, installation, access, physical reach, schedule and competing uses. All are assumed here. One percent is a convenient experimental setting. Only the product qa is relevant for coverage. Under a common 1% allocation with no local service, the US reaches its national stock at q = 3.47, China matches it at 20.05 and covers its own fleet at 115.09.

At q = 20 the central calculation has 407,479 Chinese slots versus 408,467 US. This gap of about 988 slots is far smaller than the uncertainty. Epoch's outer range across modeling assumptions runs from 1.648 to 2.830 million H100e for China and 8.468 to 14.927 million for the US. The matching rate could be **14.43 to 24.79**. These are endpoints using the lowest 5th and highest 95th estimates across variants, with no probability attached to a pair. Varying them independently is a conservative rectangle for the selected inputs. The true values need not lie within it.

### The near match to a real benchmark

[Robion](https://arxiv.org/pdf/2609.12075#page=12) reports 80 simulated robot streams served from four H100 processors with 98% deadline attainment at the nearby server. The ratio of 20 is striking. [Its evaluation](https://arxiv.org/pdf/2609.12075#page=9) uses recorded LIBERO inputs, four models, synthesized arrivals at two requests per second by default, modeled network delay and different model deadlines. The nearby RTX 6000 Pro server also serves 80. Moving to the cloud reduces deadline attainment at the authors' higher load. Twenty is a **request-serving example**. It gives no measured rate for a Chinese mix of H20, Ascend, other accelerators and their software, or even for all US chips.

[PhyAI](https://arxiv.org/pdf/2608.03682#page=24) demonstrates 32 concurrent simulator clients on eight H20s with a single action per request. It does not establish equivalence to the Robion timing test or a maximum capacity. A separate [simulation on Ascend processors](rondo.md) reports task and timing outcomes. Treating all three numbers as capacities for the same job would manufacture an international ranking.

### The ranking can reverse twice

Write C > U for the two fleets and h < H for their shared capacities. With common x = qa and k, the smaller fleet leads **if and only if**

```text
k(C−U)/(H−h) < x < (U−kC)/h.
```

The first inequality overcomes the larger local base. The second requires that the competitor has not already reached the smaller fleet's ceiling. There exists an x satisfying both exactly when k < U(H−h)/(CH−Uh). The central critical fraction is 14.85%. It ranges from 12.31% to 15.80% across the independent endpoints. At 16% local coverage no common scaling of execution gives the US more served robots anywhere inside the selected ranges.

For **10% local coverage** and a common 1% allocation, the US leads in the central case for 1.99 < q < 8.54. Three deliberately selected points illustrate the changes. Totals are rounded to machines.

| q | China served | US served | China newly served | US newly served | More served at every endpoint pairing |
|---:|---:|---:|---:|---:|---|
| 1 | 254,860 | 158,653 | 20,374 | 117,806 | China |
| 4 | 315,981 | 408,467 | 81,496 | 367,620 | US |
| 12 | 478,973 | 408,467 | 244,488 | 367,620 | China |

At 12 the US still adds more slots. This distinction matters if the question is the productivity change caused by a new service. The 10% local assumption is unmeasured. The direction example is exploratory and the settings were chosen after examining the thresholds. At 3 and 10 the relative ranking is already ambiguous across estimates.

With q = 4, halving the US allocation alone reduces its central total to 276,459 and reverses the ranking again. Supplier behavior, export permissions and latency matter more than refining the last decimal of the hardware estimate. If the buyer can commission excess compute across sites, measure the link to the actual controller. With no cross-site dispatch, the loss from pooling is exactly half the sum of local absolute demand-supply gaps less half the absolute aggregate gap. Two locations can have identical national totals and no local match at all.

## A check in actual processor units

The [frozen scheduling test](rondo.md#what-the-buyer-can-order) supplies a different exercise with a single processor type and an explicit service floor. For the two qualifying workloads, use full servers with eight Ascend 910C processors and one slot per simultaneous robot. Allow the last server to be padded to the tested load. Compare against the modeled 650,000 arrivals of that type in China by end-2025. This assumes all can be combined into the tested servers and allocated to this purpose. It is intentionally generous.

| Floor on timely task success | Scheduler | Slots per server | Slots using 1% of chips | Slots using all chips | Chips to offer a slot to each Chinese robot |
|---|---|---:|---:|---:|---:|
| 50% | Round-5 | 24 | 19,488 | 1,950,000 | 781,624 |
| 50% | RONDO | 32 | 25,984 | 2,600,000 | 586,216 |
| 60% | Both | 24 | 19,488 | 1,950,000 | 781,624 |
| 70% | Round-5 | — | — | — | — |
| 70% | RONDO | 24 | 19,488 | 1,950,000 | 781,624 |

In the permissive case a software change saves 195,408 processors at full simultaneous coverage. It even flips whether the entire gross pool would suffice. Yet even the cheaper policy would need 90.19% of the modeled arrivals. At 60% the saving is zero. At 70% one scheduler makes a tested load qualify where none previously did. Both faster workloads lack a qualifying size throughout this sensitivity range. Smaller loads were not tested. A slot satisfying a 50% benchmark is a long way from a productive factory job.

## What would decide this

Measure three separate fractions for a comparable buyer in each country. Which machines can run the new task entirely on site? What share of the rest can obtain guaranteed, compatible service at the needed deadline? How many accepted operations per scheduled hour does that service add after all failures and rework? Check first on [physical local prediction](local.md), [industrial error recovery](../productive-capacity/robotics.md) and [who can actually upgrade](README.md#who-can-upgrade). Compare forecasted and actual commitments including customers denied access. A large market for custom code can disappear without creating any interchangeable new control slots.

## Proofs

[ServiceMix.lean](../../proofs/ResearchLab/Economics/ServiceMix.lean) proves the ordering in `lead` and `reverse`, existence and the local threshold in `window` and `critical`, incremental service in `gain` and `incremental`, monotonicity in `expands`, and the loss from pooling in `separated`. It reuses [MarketOverlap.lean](../../proofs/ResearchLab/Economics/MarketOverlap.lean). Theorem `bundles` checks minimal whole-server counts.

[ExecutionScale.lean](../../proofs/Studies/ExecutionScale.lean) proves `three`, `additions` and `high_local` for **all** supplies in the selected rectangle using tenths of an equivalent and thousandths of a machine. `cross` checks the central near-tie and unequal-access reversal. `sizes` and `chips` prove the discrete capacity counts. The [application to missing calls](local.md) checks the other service comparison. The starting counts, units and rules remain explicit inputs.

## Checks

Run `just verify-controllers` from the repository root with the locked environment. [The service calculation](execution.py) uses [reviewed arrivals](chip-receipts.json), [the earlier fleet series](vintage.json) and [the scored scheduling rule](rondo.json). [Tests](test_execution.py) include 10,800 opposing-advantage cases, whole servers, missing work and ambiguous crossovers. [The scheduling checks](rondo.md#proofs-and-checks) use archived aggregates first.

Use `just verify-controllers-data .local` for [the source reconstruction](chip_records.py) with [13 files](execution-evidence.json) in `.local/power-paths/work/`. It checks hashes, 78 passages, the rating and scheduling tables, 36 country-quarter totals and 218 chip-type rows. Across both countries, cumulative figures agree within rounding with sums of quarterly additions and of chip types, maximum discrepancy 0.2 units or H100e. These are internal checks of modeled data. The [ledger](execution-evidence.json) records 44 abstract searches, 21 returning no hits, and source gaps. Run `just verify-proofs` to check the library and [reader](../../proofs/CheckControllers.lean) against 19 named result rows. The proofs do not certify data provenance or an empirical cross-country forecast.

[Release controllers-v1](../../releases/controllers-v1.json) pins the fleet computation, frozen scheduler verdict and 13 input files. With the [restored archive](../../releases/), run `just replay controllers-v1 controllers`, `just replay controllers-v1 controllers-data`, `just replay controllers-v1 knowledge` and `just replay controllers-v1 cached-controllers proofs/.lake/packages`.
