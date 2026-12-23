# Can the US add 30 GW of data centers in 2027?

**Opening that much capacity looks possible. Running it all immediately looks implausible.** The strongest evidence for the construction target is the number of buildings already underway. The hardest part of repeating it is serving growing demand from several years of openings at once, in places where power delivery is already tight. The public evidence does not give a reliable national probability of success.

Our [construction model](construction.md) now estimates 23.5 GW of newly operating facilities. The 30 GW used below is a stress test. See also the [independent generation calculation](next-supply.md).

US evidence available December 22, 2026. Each row below asks a different question.

| Claim | What would count | Assessment |
|---|---|---|
| Build 30 GW | Facilities enter service during 2027, counting only the phases accepted that year | Ambitious, with substantial construction evidence. The national project list and a uniform definition of acceptance are missing. |
| Use 30 GW continuously | Additional load averages 30 GW throughout 2027 | 262.8 TWh, over four times EIA's projected increase for all US customers. This would require extraordinary additional supply or offsetting reductions elsewhere. |
| Supply it all with new gas | Enough new, local, dependable gas capacity, including redundancy | Unsupported by the [generator schedule and manufacturer accounts](turbines.md). Most proposed startups expect to use the grid. |
| Repeat 30 GW a year | Successive cohorts mature, retain their load and obtain firm service | At 80% average draw the annual increase reaches 210 TWh. Sustaining that pace would take a sharp change in supply, displacement of other demand, or a change in how the facilities run. |

## What the forecasts count

- [Rystad, prediction 9](https://www.rystadenergy.com/news/energy-predictions-for-2027) sees **over 30 GW** of new US data centers online in **2027**, nearly 95% already in construction, 10 GW in PJM and 85% of startups using the public grid. A share of startups need not be the same share of MW. The public text does not resolve the capacity boundary. We test 30 GW as a whole-facility benchmark and show the IT interpretation separately. Its [multi-year estimate](https://www.rystadenergy.com/insights/blue-wave-likely-to-change-terms-of-us-data-center-growth-but-not-the-pace) allows for delays and expects 121 GW over 2027–30.
- [SemiAnalysis, December 12, step one](https://newsletter.semianalysis.com/p/is-the-us-running-out-of-people-to) models **about 34 GW of net US critical IT additions** for 2027. That excludes facility overhead. We treat net growth as new openings in a scenario with no closures. The article holds its build pipeline fixed when examining labor needs. It cannot establish that enough workers will be available.
- [Cleanview's Q3 construction review](https://newsletter.cleanview.co/p/data-center-construction-just-slowed) counted 58 GW being built and 65 GW operating. Construction began on 38 GW over the preceding 12 months. This supports the scale. No public crosswalk shows how much is due in 2027 on the same capacity basis. The three estimates likely cover many of the same projects. Never add them.

The **30.25 GW** in the [earlier test](schedule.md) referred to **generators serving all customers**. Of 46.80 GW scheduled in December 2025 for January–November 2026, 323 of 552 units were confirmed operating by November. They included 18.02 GW of solar, 7.69 GW of wind and 4.46 GW of natural gas, at original ratings. Only 13.16 GW reported start dates by their scheduled month. Separately, *all* generators with reported starts in that window totaled 37.13 GW at November ratings, including 5.49 GW of gas. Neither total measures data centers opened or GPUs running.

## What a site uses while it fills

Assume openings uniformly distributed through a 365-day year, electricity use rising linearly from zero after opening and a mature draw of 80% of rating. These are scenarios. For IT capacity, multiply energy by a constant power usage effectiveness (PUE) of 1.2. For whole-site capacity, overhead is already included. The 80% is an electrical load fraction. GPU utilization is unobserved.

| A single year's openings | Electricity in opening year, 12-month ramp | Modeled load at year-end | Mature mean load | Mature annual use |
|---|---:|---:|---:|---:|
| 30 GW whole facility | 35.04 TWh | 12.00 GW | 24.00 GW | 210.24 TWh |
| 30 GW IT | 42.05 TWh | 14.40 GW | 28.80 GW | 252.29 TWh |
| 34 GW IT | 47.65 TWh | 16.32 GW | 32.64 GW | 285.93 TWh |

For example, a center opening on July 1 reaches half of mature draw by December 31. It averages a quarter of mature draw over that half-year, or about one eighth over the full calendar year. Integrating over *all* opening dates gives one sixth in year one, five sixths in year two and full draw in year three. For a ramp of `r` years, the first-year share is `1/2 − r/2 + r²/6` up to one year, then `1/(6r)`. [Independent numerical tests](test_build_pace.py) check the [calculation](build_pace.py) over eight ramp lengths.

| Months from opening to mature load | 0 | 6 | 12 | 24 | 60 |
|---|---:|---:|---:|---:|---:|
| First-year TWh, 30 GW whole facility | 105.12 | 61.32 | 35.04 | 17.52 | 7.01 |

An autumn-heavy opening schedule lowers first-year use further. A facility running at low draw can still require a much larger connection for peak service. [Utilities report multiyear ramps](utilities.md) to peak demand. A peak profile does not tell us the energy profile.

## Can the national numbers fit together?

[EIA's December 2026 outlook, table 7a](https://www.eia.gov/outlooks/steo/archives/dec26.pdf#page=46) projects US consumption increasing from 4,311 to 4,368 TWh in 2027. Supply rises 65 TWh, including 8 TWh more losses and unaccounted energy. **The 57 TWh consumption increase includes data centers.** It is a forecast, with no implied spare capacity.

Rystad also puts total data center use near 400 TWh in 2027 and its share of US demand growth near two thirds. Applying that fraction to EIA's growth gives 38 TWh and would require approximately 362 TWh in 2026. Rystad's [earlier 2026 forecast](https://www.rystadenergy.com/insights/five-things-to-watch-in-the-global-power-sector-in-2026) was 343 TWh. Using that base would imply 57 TWh of data center growth alone. These are different forecast vintages and providers. The arithmetic tests their compatibility. We lack a measured common base.

Under the 12-month ramp, 30 GW whole-site leaves just **2.96 TWh** of the illustrative 38 TWh for growth at older centers. The 34 GW IT case would require older centers to shed **9.65 TWh** to fit that same figure. Even against the full 57 TWh, it leaves only 9.35 TWh for all other changes combined. Slower ramps, lower draw, efficiency gains, later openings, supply above forecast or declines in other loads could reconcile the numbers.

Another missing term is the preceding year's openings. At a 12-month ramp, every 1 GW opened in 2026 adds 4.672 TWh in 2027 as it fills. The table holds older centers flat and uses the same ramp for both cohorts.

| 2027 growth in TWh, with 30 GW new | 0 GW in 2026 | 5 GW | 10 GW | 20 GW | 30 GW |
|---|---:|---:|---:|---:|---:|
| 12 months to mature | 35.04 | 58.40 | 81.76 | 128.48 | 175.20 |
| 24 months to mature | 17.52 | 32.12 | 46.72 | 75.92 | 105.12 |
| 60 months to mature | 7.01 | 12.85 | 18.69 | 30.37 | 42.05 |

With 10 GW of earlier openings, changing the ramp from one year to two lowers 2027 growth from 81.76 to 46.72 TWh. That change alone moves the result from above to below EIA's 57 TWh national increase. At longer ramps more of the earlier fleet may still be filling, which the table omits. Reproduce any cell with the [scenario command](README.md#2027-replay), varying `--prior` and `--ramp`.

## What breaks if the pace continues?

Start a new cohort of 30 GW whole-site in each of 2027–30. The last column anchors 2027 fleet consumption at 400 TWh, holds all pre-2027 centers flat thereafter and adds only subsequent growth of the four new cohorts. All years use 8,760 hours for comparability.

| Hypothetical use | 2027 increase from new cohorts | 2028 | 2029 | 2030 | 2030 US data center total |
|---|---:|---:|---:|---:|---:|
| 12 months to 80% | 35.0 | 175.2 | 210.2 | 210.2 | 995.7 TWh |
| 12 months to 50% | 21.9 | 109.5 | 131.4 | 131.4 | 772.3 TWh |
| 60 months to 80% | 7.0 | 42.0 | 84.1 | 126.1 | 652.3 TWh |
| 20 percentage points per calendar year toward a 75% load factor | 39.4 | 78.8 | 118.3 | 157.7 | 754.8 TWh |

The last row uses an alternative calendar convention inspired by [EPRI, pp. 14–15](https://restservice.epri.com/publicdownload/000000003002034696/0/Product#page=14). It gives every opening 20% of mature energy in year one. This is a sensitivity, independent of the continuous ramp. [Berkeley Lab's reference case](energy.md) is 649 TWh in 2030. Under the 12-month ramp, 30 GW per year and flat older demand, reaching that reference would require a mature average draw of about 33.4%. The five-year ramp comes close even at 80%, but it leaves substantial growth after 2030.

The largest year-on-year increase in [US electricity end use](https://www.eia.gov/totalenergy/data/browser/?tbl=T07.06) over 1990–2025 was 163.0 TWh in 2010. The highest rolling four-year average increase was 89.1 TWh per year in 1992–96. By comparison, fully mature 30 GW additions at 80% would eventually **increase annual use by 210.24 TWh each year** until retirements, efficiency or changing demand matter. Future supply could grow faster than this historical sample.

### Turn the question around

For a common ramp that eventually flattens, with no retirements and no offsets, the sustainable annual whole-facility additions in GW are `annual TWh available for new demand ÷ (8.76 × mature draw fraction)`. Treat each comparison below as a hypothetical recurring amount devoted entirely to new centers. The one-year figures are particularly demanding assumptions to repeat.

| Annual consumption growth available | Openings at 80% mature draw | Openings at 50% | Mature draw compatible with 30 GW every year |
|---|---:|---:|---:|
| 38 TWh, illustrative data center share of 2027 growth | 5.4 GW/yr | 8.7 GW/yr | 14.5% |
| 57 TWh, all projected US growth in 2027 | 8.1 GW/yr | 13.0 GW/yr | 21.7% |
| 89.1 TWh, highest four-year national average since 1990 | 12.7 GW/yr | 20.4 GW/yr | 33.9% |
| 163.0 TWh, highest single-year national increase since 1990 | 23.3 GW/yr | 37.2 GW/yr | 62.0% |

These are [conditional break-even rates](pace-results.json). A large backlog of empty space can open much faster than these rates in a single year. If occupied capacity later retires or each new generation needs less power, recalculate with the full age profile. Efficiency measured per computation alone says little about the total when demand for computation also grows.

The [Lean result](README.md#proven-statements) shows why slowing the ramp buys time. With constant annual openings and a common age profile, each year's increase equals the energy of the oldest cohort that year. Once it reaches maturity, making the ramp longer only postpones that growth rate. A falling load profile or fewer new sites can break the bound. The result covers these cohorts alone.

## Where the power could come from

EIA projects **more gas capacity but less gas generation**. [Table 7e](https://www.eia.gov/outlooks/steo/archives/dec26.pdf#page=51) shows electric power sector year-end gas capacity up 7.3 GW, solar PV up 40.6 GW, wind up 9.7 GW, batteries up 27.7 GW and coal down 9.0 GW. [Table 7d](https://www.eia.gov/outlooks/steo/archives/dec26.pdf#page=49) puts electric power sector generation up 65.6 TWh, with solar +68.3, wind +29.8, nuclear +14.1, gas −14.1 and coal −27.9 TWh among the changes. The sector and total-supply tables have different coverage. Do not add listed projects a second time.

Existing units matter too. One percentage point more use of the 2025 combined-cycle fleet at its [summer rating](power-inputs.json) would yield about 24.3 TWh after an assumed 5% delivery loss. Fuel, maintenance, location and peak reserves constrain that option. Annual balances cannot establish [hourly service](hourly.md). On December 16, [PJM's operations chief](https://insidelines.pjm.com/we-are-at-a-reliability-crossroads/) warned of possible controlled outages as early as summer 2027 in constrained areas around Maryland, Washington DC and Northern Virginia.

**What would change the judgment?** Look for the same project's first accepted MW, monthly metered MWh and coincident peak. Then compare dispatchable supply, battery duration and transfer capability at the affected hours. The [2027 checks](targets-protocol.md) test two observable pieces while the national count remains open.

[Assumptions and results](pace-results.json) · [Forecast inputs](outlook-inputs.json) · [Turbine schedules](turbines.md) · [Utility evidence](utilities.md) · [Run the scenarios](README.md#2027-replay)
