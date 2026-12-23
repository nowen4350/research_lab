# How much can new turbines do in 2027?

**US plans list 12.49 GW of new gas generation for all customers in 2027. Just over half of it had a reported construction start.** The biggest uncertainty is timing. Three large projects had clear evidence of more progress than their EIA codes suggested. Two developers give site timelines that extend into 2028. The [opening-year generation check](output.md) also finds that even projects which make it into service can produce much less electricity than the headline capacity suggests.

## What is actually on the schedule?

Use the November 2026 [EIA-860M inventory](https://www.eia.gov/electricity/data/eia860m/). Take positive nameplate ratings on the US Planned tab due January–December 2027. Exclude separate territory tabs. The monthly inventory covers plants of at least 1 MW. It can miss private generation, mobile units and late projects.

| Planned generation | Nameplate GW | Construction begun, GW | Due in December, GW |
|---|---:|---:|---:|
| Solar | 49.64 | 26.59 | 20.82 |
| Wind | 11.13 | 8.49 | 2.79 |
| Gas | 12.49 | 6.58 | 5.47 |
| Other | 0.40 | 0.22 | 0.20 |
| **Total** | **73.65** | **41.87** | **29.28** |
| Separate storage | 30.55 | 18.46 | 10.03 |

The 158 gas entries at 44 plants cover 11.08 GW of net summer capability. Of the 12.49 GW nameplate, 10.27 GW across 120 records includes a gas turbine (GT, CT or CS). Of those, 5.55 GW were listed as started. The rest of the broader gas category includes 1.07 GW of combined-cycle steam sections, 0.81 GW of fuel cells, 0.33 GW of engines and 0.009 GW of other steam turbines. [EIA's codes, p. 5](https://www.eia.gov/electricity/annual/pdf/tech_notes.pdf#page=5) distinguish shared shafts and separate sections. A record need not equal a machine or factory shipment.

The [December EIA outlook](https://www.eia.gov/outlooks/steo/archives/dec26.pdf#page=51) expects a net increase of 7.3 GW in electric power sector gas capacity by year-end. That forecast uses a different vintage and sector, includes retirements and counts capacity on a different basis. Our 12.49 GW counts gross nameplate on a fixed list.

## How well did earlier lists hold up?

For each year use the previous November plan. Count the **original** kW of projects reporting an operating date in that calendar year, first in December and again the following November. The [same matching rule](inventory.py) requires a unique plant and generator key, unchanged fuel, `OP` and no conflicting pending entry. This [new calendar comparison](calendar_fleet.py) covers December and excludes earlier starts, unlike the [January–November test](schedule.md). The last column counts **all** starts, including later entrants, at their revised size.

| Year | Planned GW | Confirmed in December | Confirmed after revisions | Gross gas starts GW |
|---|---:|---:|---:|---:|
| 2019 | 8.90 | 7.08 | 7.08 | 8.52 |
| 2020 | 8.72 | 5.58 | 5.47 | 7.22 |
| 2021 | 6.98 | 5.94 | 5.94 | 7.31 |
| 2022 | 11.11 | 4.46 | 4.40 | 6.98 |
| 2023 | 7.90 | 7.63 | 7.63 | 9.73 |
| 2024 | 3.10 | 1.92 | 1.92 | 2.53 |
| 2025 | 4.67 | 4.60 | 4.60 | 5.26 |

These seven years are a short baseline. The US built combined-cycle capacity much faster in [2002–03](https://www.eia.gov/TodayinEnergy/detail.php?id=54539). The November 2026 inventory still lists 64.55 GW of operating gas capacity with a 2002 start date at current ratings. That excludes retirements and can include conversions or uprates. Manufacturing capacity and available time can change.

Across 2019–25, 35.68 of 44.04 GW reported under construction or testing (U, V, TS) matched in-year, versus 1.35 of 7.33 GW at other stages. We apply the unrounded shares to 2027. As a check, replay 2022–25 one year at a time, training only through two years earlier so revised outcomes were available at each vintage.

| How to count the November 2026 plan | 2027 matched gas GW | Average absolute error in four earlier tests |
|---|---:|---:|
| Every project | 12.488 | 2.056 GW |
| One historical rate | 9.003 | 1.651 GW |
| Split by construction status | 6.420 | 1.637 GW |

The 14 MW error advantage of using status over the pooled rate is small. Omitting one training year at a time puts the status estimate between 5.58 and 7.37 GW. These are sensitivity checks. The years share training data, coding errors can persist and changed keys can count as misses. **6.42 and 9.00 GW are competing forecasts of the original list.** They give neither a confidence interval nor the total including new entrants. The [future comparison](targets-protocol.md) preserves both.

## Why December deserves a closer look

Among all seven previous years combined, 3.397 GW targeted December. Only 0.131 GW matched in-year, all at one plant. The next November showed 1.120 GW with later starts, 1.044 GW still pending and 1.102 GW with no match. There were only 47 records at 19 plants across 20 plant-years. Removing the largest repeated plant raises the fraction from 3.85% to 6.30%. That history is too concentrated to turn into a useful probability for this December.

For December 2027 alone, 47 entries at nine plants total 5.471 GW. We checked **every site with at least 200 MW due**, covering 5.4495 GW. Public filings sometimes discuss a whole station or a different rating. Retain EIA's figures for arithmetic. Use disclosures to check timing. Two smaller sites totaling 21.5 MW were outside this review.

| Site | EIA December nameplate | Evidence as of December 2026 |
|---|---:|---|
| Kingston | 1,830.6 MW | [TVA FY2026, p. 72](https://www.sec.gov/Archives/edgar/data/1376986/000137698626000041/tve-20260930.htm) describes a 1,500 MW project under construction, with $2.4 billion spent through September. Whole project operational by end-2028. Some components could start earlier. |
| Project Matador | 1,035 MW | Includes 735 MW of steam sections. [Fermi's Q3 filing](https://www.sec.gov/Archives/edgar/data/2071778/000207177826000058/frmi-20260930.htm) describes simple-cycle generation first and steam additions later. Exact unit dates unresolved. |
| Yates 9 and 10 | 965.6 MW | [Southern's Q3 filing](https://www.sec.gov/Archives/edgar/data/1004155/000009212226000069/so-20260930.htm) lists two 442 MW units due Q2 and Q3 2027. [Georgia Power](https://www.georgiapower.com/news-hub/press-releases/turbine-generator-unit-9-plant-yates.html) reported Unit 9's turbine delivered in 2025. |
| Fort St. Vrain | 478 MW | [KUNC, June 20](https://www.kunc.org/news/2026-06-20/xcel-energys-worries-about-short-term-resource-adequacy) reports a January 2028 schedule and possible acceleration to October 2027. Secondary source. |
| Hallsville | 450 MW | [SWEPCO](https://www.swepco.com/company/news/view?releaseID=12401) reports approvals, construction and a late-2027 goal. |
| R M Schahfer | 448.3 MW | [NiSource, p. 46](https://s1.q4cdn.com/829981032/files/doc_earnings/2026/q3/filing/Ni-Q3-2026-10Q.pdf#page=46) describes a 400 MW peaker under construction. That passage gives no exact commissioning date. |
| Mohave Energy Park | 242 MW | [The project timeline](https://www.mohaveenergypark.com/) lists operation in 2028. |

Of 4.0027 GW coded P (approvals not initiated), Kingston, Yates and Hallsville account for **3.2462 GW** with evidence of project progress. Reading P literally would substantially overstate how little is underway. Status alone also cannot establish on-time completion. A separate October example, Castle Bluff, shows 648 MW coded P despite [Ameren's 800 MW project approval in 2024, p. 17](https://s21.q4cdn.com/448935352/files/doc_financials/2026/q3/Q3-2026-Slides-vFINAL.pdf#page=17). The site checks are exploratory and leave the original forecasts intact.

## The timing calculation

Hold net summer ratings constant, assume service at the midpoint of the planned month and allow 5% delivery losses. Even if all scheduled gas units start and run continuously at that rating, they deliver **35.08 TWh in 2027**. Starting on the first or last day of those months gives 38.93 or 31.24 TWh. At 60% use the midpoint case gives 21.05 TWh. All are scenarios. Net summer ratings and assumed mid-month dates do not impose hard physical ceilings.

Defer all of Kingston and Mohave to 2028 in a sensitivity. Gas additions fall to **10.41 GW**, yet modeled 2027 energy falls only to 34.53 TWh because December startups have little time to run. Also move Yates 9 and 10 to May and August, keeping EIA ratings, and the result rises to **37.74 TWh**. Those months represent mid-quarter examples. Earlier starts can outweigh missing late projects.

## Could a developer bypass the grid?

[IEA, pp. 11 and 55](https://iea.blob.core.windows.net/assets/3179f7f8-01f6-4dd6-bffa-c9f7b73f1dc9/KeyQuestionsonEnergyandAI.pdf#page=55) puts combined manufacturing capacity of the leading gas turbine suppliers near 50–60 GW a year worldwide, with waits reaching five years or more. [GE Vernova, December 3, p. 7](https://www.gevernova.com/sites/default/files/goldman-sachs-industrials-and-materials-conference-2026-ge-vernova-transcript.pdf#page=7) gives an H-class example of shipment in 2027 and commissioning in 2029. The descriptions cover different parts of the process. Do not add the two lead times or assume every unit has the same schedule.

Using the [IEA's 30–70% onsite redundancy allowance](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary), serving a continuous isolated **30 GW** entirely with new gas would need roughly **39–51 GW**. That is comparable to much of the leading suppliers' global annual production capacity. Developers with earlier reservations can still take deliveries. Smaller turbines, engines and fuel cells have different supply chains. [Cleanview's earlier project scenarios](https://cleanview.co/reports/behind-the-meter-data-centers) span about 5–13 GW of onsite capacity **in total** at end-2027. Overlap with utility inventories is uncertain.

There is also a local delivery problem. [PJM's revised 2027/28 auction report, p. 4](https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2027-2028/2027-2028-bra-reserve-target-shortfall-report.pdf#page=4) reports a 6,517 MW shortfall against the reliability requirement in accredited capacity. [The 2029/30 report, p. 6](https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2029-2030/2029-2030-bra-results-report.pdf#page=6) gives 16,313.3 MW, excluding commitments above certain fixed resource obligations. These initial auction outcomes can change before delivery. They do not measure customers disconnected or data centers refused.

[Schedule aggregates](calendar-results.json) · [Forecasts and errors](gas-results.json) · [Date sensitivities](pace-results.json) · [Source manifest](outlook-files.json) · [Main assessment](targets.md)
