# From announced megawatts to working GPUs

**[Our estimate for 2027](construction.md) is 23.5 GW of newly operating US data center buildings, measured at full facility ratings.** This tells us little about spare power at peak hours or paid compute. If the slowdown implied by two construction snapshots persists, a second model gives 21.8 GW. A recovery gives 28.9 GW. A [30 GW stress test](targets.md) asks what it takes to sustain that pace.

The largest near-term electricity increase may come from buildings already open. In a one-year ramp to 80% draw, the model adds 104 TWh of demand in 2027, of which 80 TWh comes from earlier openings. [US generator records](next-supply.md) imply 87 TWh more delivered for all customers after a timing adjustment and 110 TWh without it. The generation errors are too large to infer a shortage.

The [December 23 market check](gpu-market.md) finds six public used offers among 46 GPU posts without a Sold badge, with condition missing for 22. Two rental benchmarks disagree on the direction of the two-week change for five GPU families. Paid hours remain unknown.

The baseline through December 22, 2026 uses US generation data, worldwide company disclosures and an Irish metered series. Data center totals include conventional computing unless a source explicitly isolates AI.

| Question | What we found |
|---|---|
| [What has actually gone live?](gpu-power.md) | SpaceX reports about 320,000 processors across three clusters. A worldwide quarterly sales scenario yields 1.23 million GPU equivalents. There is no order-level link between those counts. |
| [Which plants could supply the power?](power-gate.md) | A new H-class order misses 2027 in the manufacturer's example. Across 143 existing combined-cycle sites, a historical output increase clears the annual comparison but only three of ten monthly checks. |
| [How quickly did new plants produce electricity?](ramp-output.md) | First full quarter loadings averaged 65% for combined cycle and 16% for simple cycle. The comparison includes only sites that opened. |
| [Can starts predict openings?](construction.md) | The 23.5 GW estimate mostly comes from existing construction. A fixed distribution of build times misses the second snapshot. |
| [What can the fleet supply?](next-supply.md) | Adjusting scheduled additions and retirements improved estimates of fleet changes. It did worse at predicting actual generation in five annual checks. |
| [Could we forecast a utility peak ourselves?](meter.md) | Three-year compound growth gave the smallest error on three past Julys. Leaving one year out can change the winner. |
| [Can gas turbines keep up?](turbines.md) | The November 2026 list has 12.49 GW of gas generation due in 2027. Two historical models put 6.42 and 9.00 GW of that list in service during the year. |
| [How much did new gas plants generate?](output.md) | Across 31 matched projects, original dates and summer ratings at continuous output implied 134 TWh. Opening years produced 64 TWh. In 2023, plants with unchanged reported gas units generated 45 TWh more than a year earlier. |
| [Are utilities hitting projections?](utilities.md) | NOVEC's July 2026 data center peak grew by 466 MW against 666 MW projected. Dominion beat its 2025 billing forecast. These were different metrics. |
| [Are the GPUs going into service?](projects.md) | A 1,024-GPU cluster took at least 105 days from receipt to service. A separate 2,304-GPU cohort met its target quarter. A global installed share cannot be recovered from sales. |
| [Which inputs matter?](materials.md) | One delivered 168 MW building used more than 6,100 reported tons of steel and nearly 25,000 yd³ of concrete. Different designs give very different intensities. Trace 32 new [graph relationships](components.json). |
| [How much energy?](energy.md) | US data center demand grows 457 TWh from 2024 to 2030 in Berkeley Lab's reference case, or 52 GW around the clock. Our fleet calculation gives 462.5 TWh extra delivered in 2030, falling to 389.5 with a year's slip. |
| [How close was this calculation in earlier years?](history.md) | The average absolute difference from later national generation growth after a loss allowance was 67.6 TWh in four overlapping comparisons, much larger than the 5.5 TWh scenario margin. |
| [How much of the requested power gets used?](texas.md) | ERCOT found that site peaks averaged 49.8% of requested MW for data centers entering service in 2022–24. A separate survey found 14 of 429 proposed facilities expected no net grid draw in 2032. |
| [Do the grid projects open on time?](schedule.md) | Of 46.80 GW scheduled for January–November 2026 in the previous December, 30.25 GW were confirmed operating by November. Only 13.16 GW reported starts by their original month. |
| [Will the energy be there each hour?](hourly.md) | In a pooled wind and solar example with annual energy matched to load and a four-hour battery, backup still supplies 9.4–9.5% of demand across three years. |

Among completed comparisons, only the [generation schedule comparison](grid-protocol.md) had a forecast sealed before scoring. The [gas and utility tests](targets-protocol.md) and [three new comparisons](construction-protocol.md) await observations. Other results are exploratory measurements, operator reports and explicit scenarios. See the [evidence and search notes](sources.md).

## Replay

From the repository root, run `just verify-datacenter-model` first. It needs only the Git tree and locked Python environment. It recalculates the [annual scenarios](supply-results.json), [equipment and sales scenarios](build-results.json) and tests the graph, numerical bounds and historical aggregates. Change the hypothetical load with `uv run --locked --offline python research/data-centers/buildout.py size 100 --pue 1.2 --load 0.7`.

For the complete numerical replay run `just verify-data-centers .local`. The 49 exact source files (520,169,155 bytes) live under `.local/datacenters/raw/` on the compute host. Put each file at the manifest key, using the original bytes. Public URLs may be revised. All numerical replays are offline and the input checks reject changed bytes.

| Input digests | Calculation |
|---|---|
| [Eight generator files](grid-files.json) | [Sealed schedule](grid-lock.json) and [coverage](pipeline-results.json) against later inventories |
| [Five power sources](supply-files.json) plus November 2026 | [Summer MW, capacity factors, end use, net generation and demand](power-inputs.json) |
| [Four November lists](past-files.json) and national power sources | [Earlier four-year planning comparisons](fleet-history.json) against 2022–25 |
| [Four older](prior-hourly-files.json) and [three newer](hourly-files.json) hourly files | [Energy matching and flexible work](hourly-results.json) |
| [Five operator disclosures and four ERCOT files](operator-files.json) | [Reported consumption and growth](operator-results.json) and selected milestones |
| [Fifteen project records](project-files.json), [chip estimates](sales-files.json) | [Physical counts and sales flow](build-inputs.json), with [reviewed manual inputs](references.json) for context |

For the original code, use the three [release commands](../../releases/) pinned by [data-centers-v1](../../releases/data-centers-v1.json). The source digests live in the versioned manifests above.

The full replay regenerates and compares nine aggregate files, checking the forecast seal before the November test. Narrative citations and manual inputs still require source review. No GPU telemetry or private project register was obtained. The optional [literature replay](sources.md) is independent of the numerical inputs.

## 2027 replay

Start with `just verify-capacity-2027` from Git. It checks the [future forecast lock](targets-lock.json), recalculates four comparisons and runs the focused tests. Change whole-site additions, previous openings, ramp months and average mature draw with `uv run --locked --offline python research/data-centers/build_pace.py scenario --gw 30 --prior 5 --ramp 12 --share 0.8`. For IT capacity, set `--pue` to an explicit facility multiplier. The code adds only the cohorts specified.

Run `just verify-capacity-2027-data .local` for the offline numerical replay from 59 source files (401,983,831 bytes) under `.local/datacenters/raw/`. Seventeen overlap the earlier replay. The optional `just verify-capacity-2027-papers "$MARKDOWN_ROOT"` repeats the [local paper search](sources.md). All addresses and hashes are in the linked manifests. Secondary citations in the text, site identity judgments and the plotted actual/forecast boundaries require human review.

| Archived sources | Checks |
|---|---|
| [Four additional generator inventories](calendar-files.json) plus [eight](grid-files.json) and [four](past-files.json) from the original release | [Calendar totals](calendar-results.json) and [gas forecasts](gas-results.json) |
| [Nine plant generation workbooks](output-files.json) with November inventories | [New and unchanged plant production](output-results.json) |
| [Twenty outlook and project sources](outlook-files.json) plus [five power sources](supply-files.json) | [Forecast extraction](outlook-inputs.json), [national baseline](power-inputs.json) and [scenarios](pace-results.json) |
| [Nine utility reports](utility-files.json) | [Demand forecast errors and revisions](utility-results.json) |

The [capacity-2027-v1 release](../../releases/capacity-2027-v1.json) pins all three [2027 replay commands](../../releases/) to the tested code. Run `just replay capacity-2027-v1 capacity-2027` to reproduce the Git-only comparison.

## Construction replay

The [construction-v1 release](../../releases/construction-v1.json) pins both checks. Run `just replay construction-v1 construction` or `just replay construction-v1 construction-data .local` to check the original tree.

Run `just verify-construction` from Git. It repeats the [utility](meter.md) and [fleet](next-supply.md) calculations from aggregates, tests both construction models on synthetic histories and verifies the [forecast lock](construction-lock.json). For the national estimate from source, run `just verify-construction-data .local`. In addition to the locked environment, this offline recipe needs Pillow 13.0.0 in the uv cache. The optional command `uv run --locked --with pillow==13.0.0 python -c "import PIL"` prepares it.

The 27 archived files total 103,854,570 bytes under `.local/datacenters/raw/`. The [five additions](construction-files.json) are three construction charts, a data dictionary and a duration paper. The other inputs are the [Cleanview Q3 article](outlook-files.json), [nine utility reports](utility-files.json), the nine November inventories for 2018–26 from the [past](past-files.json), [grid](grid-files.json) and [calendar](calendar-files.json) manifests, and three [EIA files](supply-files.json) named `capA.html`, `capB.html` and `us_gen.csv`. Replay checks the bytes before reading the sources. [Timing and coverage notes](sources.md#construction-and-operating-dates) explain where judgment enters.

## Equipment replay

The [equipment release](../../releases/equipment-v1.json) pins these three checks to the tested code. Run `just replay equipment-v1 equipment` to use that version.

Run `just verify-equipment` from Git. This checks [GPU equivalents](gpu-power.json), [plant loading](ramp-output.json), the [factory and energy calculations](power-gate.json) and 21 tests. The [manually reviewed observations](equipment-evidence.json) have source links and locators. Rechecking the transcription requires those sources.

Run `just verify-equipment-data .local` to rebuild [quarterly mix and schedules](equipment-inputs.json), the opening study and the [same-plant comparison](dispatch.json) before repeating the energy calculations. It uses 23 archived files in `.local/datacenters/raw/`. Use nine November 2018–26 inventories from the [calendar](calendar-files.json), [earlier](past-files.json) and [grid](grid-files.json) manifests, [nine EIA-923 archives](output-files.json), the [chip series](sales-files.json), the [December GE transcript](outlook-files.json) and [three GE publications](equipment-files.json). The prior construction and fleet results remain separate inputs from the [construction replay](#construction-replay).

Run `just verify-equipment-papers "$MARKDOWN_ROOT"` against the [arXiv collection](sources.md#literature-first) to check retrieval and the selected full text. All three recipes run offline.

## GPU market replay

The [December 23 release](../../releases/gpu-market-v1.json) pins the code and input digests. Run `just replay gpu-market-v1 gpu-market` for the original tests and `just replay gpu-market-v1 gpu-market-data` for the three tables using the saved files.

Start with `just verify-gpu-market` from Git and the locked Python environment. The [tests](test_gpu_market.py) reconcile [broker counts](gpu-market-results.json), [benchmark comparisons](rental-comparison.json), [price changes](rental-results.json) and the illustrative receipts ceiling. The [market note](gpu-market.md) describes sources and exclusions.

For the raw replay, `just verify-gpu-market-data .local` checks 83 files totaling 5,395,118 bytes under `.local/datacenters/raw/`. The [listing reader](gpu_market.py) uses the [32 hardware inputs](gpu-offer-files.json) and [37 colocation inputs](colo-offer-files.json). The [price reader](rental_prices.py) uses [eight Ornn inputs](rental-files.json) and [six Silicon Data inputs](silicon-files.json). The pages were captured separately on December 23, 2026. The readers check the saved bytes, category cursors, post IDs, public status and condition fields, settlement calendars and window arithmetic. Live URLs change. A later snapshot needs its own lock.

## Proven statements

[`Studies.DataCenters.spot_revenue_iff`](../../proofs/Studies/GpuRentals.lean) bounds gross receipts in cents given nonnegative daily prices per GPU-hour and a fixed nonnegative daily hours limit. The upper bound is attainable if all hours can sell at those prices. [The application](gpu-market.md#how-much-extra-work-would-offset-a-lower-price) uses an illustrative fleet. `just verify-proofs` checks the [B300 example](../../proofs/CheckRentals.lean) against the published sums.

Run `just verify-proofs` using the [pinned Lean setup](../../proofs/). [DataCenters.lean](../../proofs/Studies/DataCenters.lean) applies [Buffer.lean](../../proofs/ResearchLab/Economics/Buffer.lean). With one-hour steps, 1 GW constant demand, lossless storage and unlimited charging power, `hourly_storage_iff` characterizes a repeating feasible GWh inventory at annual parity. [Enumeration](test_hours.py) and [hourly data](hourly-results.json) connect the formula to numbers. In a closed cohort of 100 shipped GPUs with 60 active and 90 slots, `possible_installations` allows 60–90 installed. [Tests](test_buildout.py) enumerate the example. `november_peak_bound` limits simultaneous power and total energy from a sum of individual site peaks. The [Texas example](texas.md#what-the-measured-peaks-bound) explains time units and measurement assumptions. The proofs rely on those assumptions.

[Cohorts.lean](../../proofs/ResearchLab/Economics/Cohorts.lean) defines annual additions and a common profile of use by age. `cohort_change` separates new load and changes in earlier cohorts. `constant_entry_change` gives the exact annual difference for fixed additions, even with declining use. `cohort_growth_floor` supplies a lower bound if the profile starts nonnegative and never declines. In [DataCenters.lean](../../proofs/Studies/DataCenters.lean), `Studies.DataCenters.annual_build_floor` specializes the result to at least 30 GW added annually and at least 7,008 GWh per GW for the oldest cohort. Under those assumptions the annual change from these cohorts is at least 210,240 GWh. [Tests](test_build_pace.py) check the conversion, 81 short profiles and 240 combinations of additions and monotone profiles. The theorem cannot tell us which ramp will occur.

[Mixtures.lean](../../proofs/ResearchLab/Economics/Mixtures.lean) proves `mixture_bound` for nonnegative weights summing to one. [Construction.lean](../../proofs/Studies/Construction.lean) applies it in `Studies.Construction.operating_ceiling`. Assume the same mix of delays for every month and a 58 GW backlog. If each delay satisfies $72B+100Y \le 6925$ for backlog and annual openings in GW, the mixture yields at most 27.49 GW of openings. [Construction replay](construction.py) checks all 43 inequalities on the archived series. [Tests](test_construction.py) check the certificate, mass balance and the way monthly electricity use adds up. This does not constrain changing completion rates.

## Next observations

Track original commissioning dates, partial deliveries, customer acceptance and first useful GPU-hours on the same cohort. For electricity, use held-out regional years and a fixed build plan with measured delivery constraints before claiming firm service. Keep annual energy, peak demand, locally deliverable power and actual work separate throughout.
