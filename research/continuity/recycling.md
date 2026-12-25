# Is recovered germanium a repeatable source?

**There is evidence of delivery. The annual replacement rate remains unresolved.** The Defense Logistics Agency (DLA) reports 4,396 kilograms delivered to date. Two earlier production figures add to precisely that amount. Reusing all three as independent receipts would be unsafe. The percentage of US consumption attributed to recovery has a separate denominator problem.

[Quantities and source vintages](recycling.json) · [Recalculation](germanium.py) · [Material stages](stages.md) · [Why orders and receipts differ](antimony.md)

## Which quantities can we add?

These are hand transcriptions from the public DLA histories under Strategic Materials. The cited reports describe ingots at 5N purity. The dates label fiscal histories, which can contain forward-looking and cumulative figures.

| History and locator | Reported physical amount | Separate information |
| --- | --- | --- |
| [FY2023, Germanium Recovery Program, item d](https://www.dla.mil/Portals/104/Documents/Headquarters/History/2023AnnualHistory.pdf#page=151) | 2,960 kg produced | Reported as 10% of annual US consumption |
| [FY2024, Germanium Recovery Program, item 5](https://www.dla.mil/Portals/104/Documents/Headquarters/History/FY%202024%20History.pdf?ver=pFgqPR-fwQy7dUvSFY783A%3D%3D#page=190) | 1,436 kg produced | Reported as 8%. Feed depends on collecting retired material. A 3,000 kg delivery was anticipated for FY2025. |
| [FY2025, Germanium Recycling and Recovery Program, item 7](https://www.dla.mil/Portals/104/Documents/Headquarters/History/FY%202025%20History.pdf#page=150) | 4,396 kg delivered to date | A further 7,040 kg was expected for a projected total of 11,436 kg. |

The FY2025 history also reports 54 managed materials and delivery to Congress of a requirements report and a separate shortfall briefing (items 1–2 and introductory text). The 54 count describes managed materials. It cannot fill in the missing itemized [shortfall list](minerals.md#different-official-lists).

The cumulative number is compatible with full delivery of the earlier two quantities and no newer production. It is also compatible with positive additional production held back from delivery. With no opening stock, losses or other assignments in a common account, `ending = 2960 + 1436 + later production − 4396`. Any nonnegative later production is possible if ending stock is free to vary. This calculation assumes the earlier amounts are disjoint flows and have a common scope. The numerical equality does not prove that premise or identify the lots. Nor does it establish a missed delivery. The stated FY2026 expectation is **excluded**. We did not locate a later dated receipt establishing that increment by December 25, 2026.

## Which year is the denominator?

A [November 2025 Army article](https://www.army.mil/article/289087/fort_lee_cascom_safety_team_partners_with_dla_strategic_materials_to_recycle_radioactive_commodities_germanium_a_commodity_critical_to_national_security) gives approximately 3,000 kg recovered per year and compares this with about 30,000 kg of US consumption in 2022, citing USGS. The division is correct against a published estimate. The dating matters.

| USGS publication | Estimated 2022 consumption, kg | What to keep separate |
| --- | ---: | --- |
| [2023 summary, statistical table](https://pubs.usgs.gov/periodicals/mcs2023/mcs2023-germanium.pdf#page=1) | 30,000 | Latest year estimated. Footnote 3 covers metal and germanium dioxide in contained kg. |
| [2024 summary](https://pubs.usgs.gov/periodicals/mcs2024/mcs2024-germanium.pdf#page=1) and [2025 summary](https://pubs.usgs.gov/periodicals/mcs2025/mcs2025-germanium.pdf#page=1) | NA | The 2021 observation remains at 30,000. |
| [2022 Yearbook, released July 2025, table 1](https://pubs.usgs.gov/myb/vol1/2022/myb1-2022-germanium.pdf#page=8) | NA | The year in the title is the observation year. |
| [2023 Yearbook, released January 2026, table 1](https://pubs.usgs.gov/myb/vol1/2023/myb1-2023-germanium.pdf#page=7) | NA | The 2022 import total for metal and dioxide is also 30,000 kg. Imports for consumption and domestic use are different series. |
| [2026 summary, version 1.3](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf#page=92) | NA | All consumption entries after 2021 are unavailable. The table still gives net reliance above 50%. |

NA is unavailable, never zero. The later yearbook does not supply a new numerical estimate. We cannot tell which edition or series informed the Army account. We also cannot turn one program's annual output into US secondary production. Scrap generation, collection, processing rates, delivery and final qualification are separate measurements. Reuse of old scrap and recirculation of new manufacturing scrap should be measured separately.

## How much rounding could explain?

This is an exploratory consistency test. The agency does not state a common reference year, scope or rounding rule. Take the reported kilograms as exact. Let `a` be kg, `p` the quoted number of percent, `d` the total in kg and `e` the allowed deviation in **percentage points**. If `p > e ≥ 0`, the expression `|100a/d − p| ≤ e` gives the interval `[100a/(p+e), 100a/(p−e)]`.

| Report | Total if exact | Total with ±0.5 points, rounded to kg |
| --- | ---: | ---: |
| 2,960 kg at 10% | 29,600 | 28,190–31,158 |
| 1,436 kg at 8% | 17,950 | 16,894–19,147 |

There is no overlap. If these are two different annual totals for the **same measured population**, the second would have to be more than 32% lower. This is a requirement of the interpretation, not evidence that US consumption fell.

More generally take finitely many positive masses and positive reported shares. The least allowance for a common total is

`max over ordered pairs i,j of (pᵢ aⱼ − pⱼ aᵢ) / (aᵢ + aⱼ)`.

To see why, set `x = 100/d`. Each observation gives a lower and an upper limit on `x`. Every lower bound must fit under every upper bound. Choose the smallest upper bound to attain feasibility. Rearranging the pair tests gives the formula. In this example the least allowance is **2330/1099 ≈ 2.1201 points**. One compatible total at that boundary is 24,422.22 kg, rounded. A 30,000 kg reference gives 9.87% and 4.79%. A changed population, changed year or rough reporting convention could all explain the difference.

[ReportedShares](../../proofs/ResearchLab/Economics/ReportedShares.lean) proves the reciprocal change of variables (`inverse`), pair test (`cross`), common criterion (`threshold`), inconsistent pair (`witness`), attainment (`least`) and single-report inversion (`interval`). [ShareAudit](../../proofs/Studies/ShareAudit.lean) checks `tolerance`, `rounding`, `attainable`, `moving` and `balance` for the stated kg and definitions. [The Lean input check](../../proofs/CheckContinuity.lean) binds the hand-entered figures to the calculation. The data replay reads the six USGS tables and Army passage. Access to the DLA histories was through the public web reader. We could not archive those three PDFs on the lab host.

**Discriminating check.** Obtain a dated receipt and acceptance ledger by reporting period and material class, including opening and closing work in process, alongside the definition, vintage and period of total US use. Verify whether the early production lots account for later deliveries. Count only accepted matching mass against consistently defined demand.
