# Can a drying grid burn more fossil fuel as it decarbonizes?

In the [California Energy Commission's October 2026 series](https://www.energy.ca.gov/data-reports/energy-almanac/california-electricity-data/california-electrical-energy-generation), in-state fossil generation **rose in 8 of the 12 years when hydro fell**, versus **2 of 12 when hydro rose**. In the last two years both fell. The short-run cost of losing water and the long-run decline of fossil generation can coexist. These 24 adjacent changes share years. Do not treat them as independent trials or extrapolate 8/12 into a forecast.

## The Army question

The [federal record](https://www.govinfo.gov/app/details/GOVPUB-D101-PURL-gpo147663) dates Brosig and colleagues' *Implications of Climate Change for the U.S. Army* to **2019**. The [War College study, PDF pp.4–6](https://www.govinfo.gov/content/pkg/GOVPUB-D101-PURL-gpo147663/pdf/GOVPUB-D101-PURL-gpo147663.pdf#page=4) pairs higher cooling loads with stress on power generation and the grid. It also explores migration, disaster relief and Arctic competition. Its Bangladesh example is a contingency exercise. [PDF p.32](https://www.govinfo.gov/content/pkg/GOVPUB-D101-PURL-gpo147663/pdf/GOVPUB-D101-PURL-gpo147663.pdf#page=32) considers easier access to hydrocarbons. None supplies odds of US collapse, a date for war or a forecast of extraction. A study of risks is distinct from adopted Army policy.

There are three separate decisions. Generators can burn fuel at existing plants in a shortfall. Utilities can later keep or buy backup capacity even if its annual use falls. Firms can invest in extraction only if prospective returns justify financing, transport and development. Only the first decision has a direct test here. To establish lock-in, follow capacity renewals, retirement deferrals and fuel contracts after matched shocks. For the Arctic, compare actual investment, output and delivered costs with projects outside the affected area. Access alone says little about extraction.

## Check all years

Take the [workbook](https://www.energy.ca.gov/sites/default/files/2026-10/California_Electrical_Energy_Generation_2001-2025_ada.xlsx), sheet *For Website*, first block only, 2001–25. Round each input level to the nearest GWh. Sum in-state gas, coal, oil and petroleum coke. Keep net imports separate because their upstream fuel is unknown. These are generation units. Do not infer emissions or fuel mass from a fixed conversion. Prices, heat, imports, retirements, changing technology, pumped storage and grid constraints can all affect the signs.

| Annual change, TWh | System total | Hydro | Fossil | Solar PV | Net imports | Other in-state |
|---|---:|---:|---:|---:|---:|---:|
| 2020 | −4.00 | −17.08 | +6.21 | +2.04 | +4.62 | +0.22 |
| 2021 | +6.55 | −6.87 | +5.05 | +4.96 | +2.28 | +1.13 |
| 2023 | −5.42 | +14.30 | −2.41 | +2.15 | −18.68 | −0.78 |
| 2024 | −2.80 | −2.73 | −7.71 | +9.18 | −3.36 | +1.81 |
| 2025 | −10.68 | −1.65 | −12.19 | +5.04 | −0.19 | −1.69 |

The [full changes](climate.json) retain source rounding differences. A fall in local hydro is an observable comparison, an imperfect proxy for drought. In 2021 system generation grew and lower hydro added to the gap. In [wet 2023](https://www.energy.ca.gov/data-reports/energy-almanac/california-electricity-data/2023-total-system-electric-generation) the largest offset was lower imports. In 2024 solar PV alone grew by more than the hydro decline. In 2025 system supply fell by over six times the hydro loss. Even if fossil output falls it could still be higher than under normal water conditions.

[Qiu et al., PNAS 2023](https://pubmed.ncbi.nlm.nih.gov/37410866/) estimate that in extreme drought an individual western US plant could raise fossil generation by as much as 65% against average conditions. Over 54% of estimated drought-induced generation crossed electricity regions in their 2001–21 analysis. The first number is an upper example for individual plants. The second explains why state totals can hide the response. Their comparison overlaps our dates and population. Neither assigns a fraction of the California changes to human-caused warming or estimates the global climate feedback.

## A conditional rule

For the same place and hours, start from a balanced baseline. Let H be lost hydro, T additional load, A additional deliverable clean energy or avoided load, and B available fossil backup. Assume clean options go first and there are no other sources. The residual is `max(0,H+T−A)`. Fossil generation increases by the smaller of that and B. The remainder goes unserved. Storage counts only usable discharge without double-counting its charge. Any import whose generation is unknown needs a separate case.

With 100 MWh lost, 20 MWh extra demand and 30 MWh clean relief, 100 MWh of backup allows 90 MWh of extra fossil burn in electricity units. Only 40 MWh available leaves 50 MWh unserved. With 120 MWh clean relief neither occurs. These are illustrative inputs. An annual sum cannot establish hourly deliverability. The next comparison should match weather and demand by hour, trace imports, observe outages, and estimate the extra use against the same system with normal water. To connect this with conflict, also measure who controls the remaining supply, their alternatives and the cost of refusal.

## Replay

`just verify-climate` rebuilds from the saved annual rows and runs [tests](test_climate.py) including 1,296 enumerated dispatch cases. `just verify-climate-data .local` re-reads six [pinned sources](climate-files.json) in `.local/climate/v1/` and extracts 225 workbook cells. [Code](climate.py). The frozen catalog metadata is XML saved as text. The archived PNAS record checks the abstract. The annual workbook is the sole numerical input to the sign comparison.

On 27 December 2026 the local query `lab-papers --json search '"drought" "hydropower" "fossil"' --scope abstract --source both --order newest --limit 5` returned [PMID 37410866](https://pubmed.ncbi.nlm.nih.gov/37410866/) and [PMID 39662404](https://pubmed.ncbi.nlm.nih.gov/39662404/). Only the western US study supplied the plant comparison. Same search for `"climate change" "Army War College"` gave zero. No year filter. PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. Checked national catalog and California sources directly. This is an exploratory comparison chosen after reading the table.

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 climate`, `just replay race-v1 climate-data` and `just replay race-v1 knowledge`.
