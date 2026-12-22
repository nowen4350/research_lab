# Can the US power the buildout?

**If the rest of demand stayed flat, the currently listed changes could roughly match one central data center scenario in annual energy.** That comparison turns negative with modest other growth or slippage. Today's list misses projects that will be proposed later. The balance below measures how much more supply, dispatch, efficiency or demand adjustment would be needed under stated assumptions. It cannot certify reliability or predict outages.

## Scale of demand

[Berkeley Lab's June 2026 update](https://bies.lbl.gov/publications/united-states-data-center-energy-2025) estimates 192 TWh in 2024 for US data centers, excluding cryptocurrency mining. Its historical series ends in 2024. The 2025 estimate already includes projections. The [report, pp. 7–10](https://www.energy.gov/documents/united-states-data-center-energy-usage-report-2025-update#page=9) models chips, servers, networking, storage and facility overhead.

| US scenario | 2030 TWh | Growth from 2024 TWh | Extra continuous GW |
|---|---:|---:|---:|
| Compounded low | 521 | 329 | 37.6 |
| 15% fewer GPUs and ASICs shipped and installed | 578 | 386 | 44.1 |
| Reference | 649 | 457 | 52.2 |
| Higher inference power and utilization | 782 | 590 | 67.4 |
| Compounded high | 843 | 651 | 74.3 |

The endpoints are scenarios. There are no probabilities attached. The higher inference case changes demand with the same installed equipment. In the reference case, 649 TWh ÷ 8,760 hours is 74.1 GW average. If the average draw is half the interconnection capacity, this corresponds to 148 GW of connections. Using that number as continuous demand would double the estimate.

The 457 TWh increase averages 76.2 TWh of added annual consumption each year for six years. For comparison, [EIA end use](https://www.eia.gov/totalenergy/data/browser/?tbl=T07.06) grew 239.6 TWh **in total** across all US customers from 2019 to 2025. In 2025 alone it increased 83.6 TWh. The twelve months ending September 2026 were 104.8 TWh above the previous twelve months. Those changes include data centers. Adding them again to projected center growth would double count.

Globally, the [IEA](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary) projects 485 TWh in 2025 rising to about 950 TWh in 2030, with demand from AI-focused facilities tripling. The IEA and US lab use different assumptions. Compute a US share only from a consistent series.

## What the listed projects could generate

An exploratory accounting exercise on the [November 2026 EIA inventory](https://www.eia.gov/electricity/data/eia860m/) released December 22. For each of eleven technologies, take 2024 average summer MW as the starting point. Express both fleets in energy terms at 2025 national capacity factors. This isolates the effect of changing the fleet. We use net summer capability here and nameplate for the separate [schedule test](schedule.md).

| Change relative to the 2024 fleet | Additional annual TWh delivered in 2030 |
|---|---:|
| Change already visible in the November 2026 OP inventory | +141.1 |
| New plants currently planned through 2030 | +440.7 |
| Scheduled retirements | −119.3 |
| **Net change** | **+462.5** |

For each change in MW, multiply by the applicable share of the year, capacity factor, 8,760 hours and 0.95, then divide by a million to get TWh. The delivery factor uses the [EIA historical loss estimate](https://www.eia.gov/tools/faqs/faq.php?id=105&t=7) as a simplifying assumption. It can overstate losses for behind-the-meter generation. Most of the increase comes from solar PV (+381 TWh), gas combined cycle (+136) and wind (+103). Coal falls by 145 TWh.

| Additional annual demand outside data centers, 2024 to 2030 | Remaining TWh with low DC use | Reference | High |
|---|---:|---:|---:|
| None | +134 | +6 | −188 |
| 1% per year, adding 241 TWh | −108 | −236 | −430 |
| 926 TWh, implied only if NERC includes Berkeley Lab's reference demand | −792 | −920 | −1,114 |

Positive values mean more modeled incremental energy than incremental demand. Negative values leave a requirement for other sources or less demand. The last row fixes the lab's conditional estimate of other growth even when varying data center demand. We have no independent decomposition of the NERC total.

**The +5.5 TWh reference difference with flat other demand is small relative to modeling error.** The same method applied to [four older November lists](history.md) missed growth inferred from later capacity at fixed rates by 45.3 TWh on average in absolute terms. Against growth in total net generation after the loss allowance, the corresponding error was 67.6 TWh. Losing 1.25% of the listed additions' energy erases it. In the opposite direction, only 38.2% of nameplate MW starting in 2023–November 2026 and still operating appeared by unit and fuel in the December 2022 plans. See the [two directions of the schedule test](schedule.md#reverse-the-denominator).

| One change at a time | Modeled TWh increase |
|---|---:|
| Only planned units already under construction or in testing finish | 177.5 |
| All planned starts slip a year, retirements unchanged | 389.5 |
| Use 2024 capacity factors on both fleets | 474.1 |
| Expected temporary outages return to service | 484.9 |
| Use 2024 factors and leap-year hours for the baseline, 2025 factors for 2030 | 495.3 |
| Treat the December 2030 fleet as available a full year | 522.6 |
| All future retirements deferred | 581.8 |
| Combined-cycle gas runs five percentage points less or more in 2030 | 329.4 to 595.7 |

Delivering 457 TWh from one technology alone at the same factors would require about 60 GW nuclear, 94 GW gas combined cycle, 162 GW wind or 229 GW solar PV of incremental net summer capability. They supply different hours, have different lead times and would face different fuel, grid and permitting constraints. These are energy equivalents.

## What could constrain delivery?

- [EPRI's independent development scenarios, pp. 5–7](https://restservice.epri.com/publicdownload/000000003002034696/0/Product#page=5) span about 380–790 TWh of US data center demand in 2030. Its reference-policy cases would build 6.6–13.7 GW of gas capacity per year against 5.7 GW in the previous five years. It uses a different model and project universe.
- [PJM](https://insidelines.pjm.com/pjm-files-amended-reliability-backstop-proposal/) reported a 6,831 MW shortfall against its 2028/29 capacity auction target and proposed a procurement response. Capacity accreditation and regional peak requirements differ from annual generation. That number cannot be added to our national energy balance.
- The [IEA's analysis](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary) puts reliable onsite gas infrastructure at 30–70% above load in its examples. Turbines, transformers, fuel and redundancy remain necessary even if a new facility relies less on grid connections.
- In [Texas](texas.md), 332 of 429 proposed facilities reported plans for on-site supply or storage. Only 76 expected to run primary generation in normal operations.
- Our [three-year hourly exercise](hourly.md) holds total load fixed. It shows what annual accounting misses when wind and solar supply the same annual energy in different places.

## Scope and replay

[Inputs](power-inputs.json) come from [EIA fossil](https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_6_07_a) and [nonfossil](https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_6_07_b) tables 6.07, [net generation](https://www.eia.gov/totalenergy/data/browser/?tbl=T07.02A), table 7.06, the lab report and EIA-860M. Applying the published factors to each year's time-adjusted summer capacity, the included groups reconstruct 97.8% and 97.6% of reported net generation in 2024 and 2025. This is a coverage check using related tables.

[Extraction](power_inputs.py) uses 20,633 operating units and 1,781 planned units in coal, four natural gas technologies, geothermal, conventional hydro, nuclear, solar PV, solar thermal and wind. Plans total 201.8 GW, or 184.7 GW after calendar weighting. The 173 scheduled retirements total 40.1 GW, or 35.9 GW weighted. Count an addition from the month after entry and a retirement from the month after exit. Assume the 47 MW of overdue plans start before 2030. Assign June to 732 MW missing a retirement month.

We exclude storage as a net source, 37.7 GW of other operating technologies and 1.36 GW of other plans. There are 69 rows with blank or zero summer MW (8.78 GW nameplate). We assign no additional output to these, as some combined-cycle ratings can be shared across units. We hold other technologies, imports, uprates and unlisted builds fixed. A single active status snapshot and an annual time-weighted historical fleet need not be comparable. The return sensitivity adds 5.98 GW listed as expected back (OA) subject to retirement dates. Storage losses beyond delivery, transmission and fuel constraints, reserve margins and changes in curtailment are outside this calculation.

See [code](supply.py), [results](supply-results.json) and [replay](README.md#replay).
