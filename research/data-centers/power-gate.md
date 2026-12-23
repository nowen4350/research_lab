# Can new plants power the 2027 US data center buildout?

**A new order for a large turbine is too late under the manufacturer's example.** The plausible 2027 sources are equipment ordered earlier, existing plants changing output, and electricity from the rest of the grid. These can pass an annual energy calculation while missing the months when customers need the power.

This is an exploratory test as of December 22, 2026. We compare the energy needed at our [23.46 GW estimate](construction.md) and at 30 GW of new whole-facility ratings. We count all data centers. The [worldwide GPU calculation](gpu-power.md) addresses a separate question. Adding its electricity to US demand would double count some equipment and import overseas load into the estimate.

## What would have to run harder?

In the one-year ramp to 80% electrical draw, annual demand grows by **103.67 TWh**. Only 23.76 TWh comes from 2027 openings. The other 79.91 TWh comes from filling earlier buildings. The [all-customer fleet calculation](next-supply.md) gives 91.88 TWh more generation from changes in the fleet, including plants already scheduled. After a 5% delivery allowance this gives 87.29 TWh.

Assume other demand and net imports stay flat. That leaves **16.39 TWh delivered**, or **17.25 TWh at the generators**. We ask whether existing combined-cycle plants have previously run enough harder to cover this difference. We do not credit spare capacity based on a plant's nameplate.

[The same 143 plants](dispatch.json), representing 90.595 GW of net summer capability, had the following average loading in January–October.

| 2022 | 2023 | 2024 | 2025 | 2026 preliminary |
|---:|---:|---:|---:|---:|
| 59.67% | 62.70% | 61.42% | 59.50% | 60.25% |

The required full-year increase in loading is 17.25 TWh ÷ (90.595 GW × 8.76 thousand hours) = **2.17 percentage points**. Applying that increase to the latest ten-month average gives 62.43%. The 2023 comparison at 62.70% clears it. Annualizing the difference between the two ten-month periods gives 18.46 TWh delivered.

| 2027 US facility openings | Extra annual demand | Fleet change after losses | Extra from repeating the best historical difference | Balance |
|---|---:|---:|---:|---:|
| 23.46 GW | 103.67 TWh | 87.29 TWh | 18.46 TWh | +2.08 TWh |
| 30 GW | 110.29 TWh | 87.29 TWh | 18.46 TWh | −4.55 TWh |

For the second row scale only 2027 openings by 30/23.464, holding their timing and the other cohorts fixed. This differs from accelerating completion dates. Totals use unrounded inputs. Every extra TWh of other demand lowers either balance by one TWh. Even the smaller case has little room in this particular comparison.

**The monthly check is harder.** Using the same 2023 comparison in every month, only February, March and September clear a flat 2.17-point increment. August clears just 0.38 points and October drops 0.15. Surplus March energy cannot supply August customers by itself. This is a diagnostic for a constant increment. Actual load is seasonal and uneven across regions.

The numbers do not identify a US shortage. The fleet model missed changes in annual generation by about 65 TWh on average in five historical comparisons. Taking every scheduled date literally gives 109.78 TWh delivered before changing dispatch. Conversely, the historical difference may be unavailable under different gas prices, transmission constraints, outages or weather. We selected the strongest comparison year after looking. Its ten months give no evidence for November or December 2026.

### Which plants count?

We joined [EIA-860M](https://www.eia.gov/electricity/data/eia860m/) inventories to [EIA-923](https://www.eia.gov/electricity/data/eia923/) plant-level net generation using plant ID. The [screen](cc_dispatch.py) requires identical gas unit IDs, ratings, mover types and start dates in every November inventory from 2022 through 2026. All must be operating, with positive summer ratings. Keep sites with a combined-cycle combustion section or single-shaft machine and at most the associated steam sections among their gas units. Exclude one otherwise eligible site with a reported gas fleet change due by the end of 2027.

Require all ten monthly natural gas observations in every year. Retain reported zeros, exclude blanks and require monthly reporters in each final annual file. The preliminary 2026 file lacks the frequency field. Calculate loading from total gas-fired kWh divided by combined summer kW times actual hours, including leap day. These sites are a selected part of the US grid. The calculation holds other plants fixed and never sums each site's individual best year. The sites may already serve other customers.

## From factory to electricity

[GE Vernova's 2025 10-K](https://www.sec.gov/Archives/edgar/data/1996810/000199681026000015/gev-20251231.htm) and [September 2026 10-Q](https://www.sec.gov/Archives/edgar/data/1996810/000199681026000163/gev-20260930.htm) report worldwide gas turbine orders and sales in physical units.

| Period | Orders GW | Sales GW | Units sold |
|---|---:|---:|---:|
| 2025 | 29.8 | 15.3 | 81 |
| First nine months of 2026 | 36.7 | 12.8 | 86 |
| Q3 2026 alone, included above | 16.6 | 5.3 | 32 |

Q3 sales annualize to 21.2 GW. That is consistent in scale with the manufacturer's [20 GW output target](https://www.gevernova.com/news/press-releases/ge-vernova-reports-second-quarter-2026-financial-results-raises-2026-financial). Sales, factory completions and plant startups have different dates. The [Q3 equipment backlog plus reservations](https://www.gevernova.com/sites/default/files/gev_webcast_pressrelease_10282026.pdf#page=1) was 122 GW. This equals 6.1 years at a constant 20 GW a year. Reservations can change, products vary, and subsequent capacity can grow. The ratio does not determine a buyer's place in line.

The [December 3 transcript, pp. 4–7](https://www.gevernova.com/sites/default/files/goldman-sachs-industrials-and-materials-conference-2026-ge-vernova-transcript.pdf#page=4) describes sales of slots for 2030–32, six to twelve months to bring newly installed factory machinery up to speed, and an H-class example with 2027 shipment and 2029 commissioning. The [factory tour](https://www.turbomachinerymag.com/view/turbo-tour-ge-vernova-s-gas-turbine-manufacturing-facility) also describes months of testing. No source gives a plant-by-plant ledger of free slots. We leave manufacturing inside the shipment schedule to avoid adding the same wait twice.

### A conditional production schedule

Give a hypothetical order 5 GW of turbine equipment. Each month dispatch the smaller of the amount remaining and the buyer's assumed fraction of annual factory throughput divided by twelve. Start at 20 GW/year. Ramp the increments to 24 in 2028 and 30 in 2030 from January of each target year. A 6- or 12-month linear ramp gives 23 or 22 GW of total production in 2028. Target dates come from GE. Ramp placement and the buyer's allocations are our assumptions.

For each batch take the later of site readiness and shipment plus 24 months. Assume fuel, interconnection and construction are ready and commissioning can start immediately then. This optimistic calculation permits fractional turbines and ignores commissioning time after it begins.

| First shipment allowed | Share of worldwide output | Final shipment | First commissioning | Final batch begins commissioning |
|---|---:|---|---|---|
| Jan 2027 | 100% | Mar 2027 | Jan 2029 | Mar 2029 |
| Jan 2027 | 10% | Apr 2029 | Jan 2029 | Apr 2031 |
| Jan 2030 | 10% | Sep–Oct 2031 | Jan 2032 | Sep–Oct 2033 |

Even the first row gives **zero 2027 electricity**. A 2030 shipment is an illustrative interpretation of a slot year. No supplier has promised those dates for this order. Other suppliers, stocks and turbine classes have different calendars.

### What if smaller machines arrive faster?

[GE's TM2500 examples](https://www.gevernova.com/gas-power/products/gas-turbines/tm2500) describe possible grid connection within 30 days of signing and a California installation of four 30 MW units. To supply just the 16.39 TWh difference above, divide by each unit's electricity after 5% delivery losses and round up.

| Start and draw | 30 MW units required |
|---|---:|
| January 1, continuous full output | 66 |
| January 1, 60% | 110 |
| July 1, 60% | 218 |

GE reported selling 39 aeroderivatives across **all** models worldwide in the first nine months of 2026. That comparison gives a sense of scale. A unit can be moved or leased. Available inventory, emissions approval, fuel and grid access are unverified. Moving an existing unit can reduce capacity elsewhere.

## Which 2027 projects were already underway?

The [November list](turbines.md) reports 120 turbine-related entries at 31 plants, totaling 10.273 GW nameplate. Exact plant and generator IDs with positive turbine ratings appear for 6.705 GW in November 2025 and 3.576 GW in both November 2024 and 2025. We match any target date and retain the current cohort's kW. The 3.568 GW missing in both earlier snapshots could include revised identifiers or earlier orders. As a comparison, 77.5% of the 30.786 GW of 2020–25 actual turbine starts appear on the previous November list. The 65.3% for 2027 concerns planned starts, so these percentages cannot estimate on-time completion.

There is better evidence at one project. Georgia Power reported [delivery of the first Yates turbine in August 2025](https://www.georgiapower.com/news-hub/press-releases/first-new-natural-gas-turbine-delivered-to-georgia-power-plant-yates.html) and [Unit 9 equipment in December 2025](https://www.georgiapower.com/news-hub/press-releases/turbine-generator-unit-9-plant-yates.html). [Southern's September 2026 10-Q](https://www.sec.gov/Archives/edgar/data/1004155/000009212226000069/so-20260930.htm) lists projected service in Q1, Q2 and Q3 2027 for Units 8–10. Unit 9 alone implies roughly 16–18 months from the delivery announcement to its projected quarter. These are Mitsubishi simple-cycle machines. This observation cannot verify GE's H-class example.

### Energy once the units start

Apply [monthly output from 23 combined-cycle and nine simple-cycle sites](ramp-output.md) to the 2027 inventory by scheduled month, using EIA net summer kW. The entry month gets half weight. We use the measured month-zero ratio on that same denominator and allow 5% delivery losses. Each unit follows the profile from its own start. Use the combined-cycle profile for CT and CS and for separate steam sections CA. Use the simple-cycle profile for GT. The historical study groups by site, so sites with mixed equipment and staged steam additions are a weak match.

| Uniform delay | Simple cycle | Combined-cycle combustion or single shaft | Separate steam | Delivered total TWh |
|---|---:|---:|---:|---:|
| On schedule | 2.776 | 4.773 | 0.264 | 7.813 |
| Three months | 1.551 | 3.111 | 0.002 | 4.663 |
| Six months | 0.781 | 1.504 | 0 | 2.285 |

These cases omit 1.143 GW net summer of fuel cells, engines and other steam. If **all** 158 gas entries start on schedule and operate at 60% or 100% of net summer capability, the broader totals are 21.051 or 35.085 TWh. These are alternative calculations within the fleet. Adding them to the 87.29 TWh would count scheduled units twice. The [original forecasts](targets-protocol.md) remain unchanged.

**Next decisive evidence.** Pick one balancing area. Compare dated equipment receipts, service dates, actual generation, local fuel and firm transmission rights to the same customers' hourly loads. A successful national total cannot establish firm power at a particular building.

[Inputs](equipment-inputs.json) · [Factory and energy model](power_gate.py) · [Results](power-gate.json) · [Replay](README.md#equipment-replay)
