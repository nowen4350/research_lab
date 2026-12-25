# When the dollar total rises and less arrives

Among highly exposed US import lines with at least a 10% drop in total quantity, **190 of 1,122 counted in items** and **106 of 847 measured in kilograms** recorded higher nominal customs value in May–July 2025 than a year earlier. That is 16.9% and 12.5% respectively. The [prediction](protocol.md) of at least one in ten held in both groups.

[Main results](README.md) · [Definitions](https://www.census.gov/foreign-trade/reference/definitions/index.html) · [Record](results.json) · [Calculation](adjustment_panel.py)

## A change in mix can reverse the sign

Imagine a product with 90 units worth $1 and 10 worth $3. The order totals $120. Next year 80 units arrive, all worth $3. The value doubles to $240 even though quantity falls 20%. The same two observations also fit a single variety whose unit value rises from $1.20 to $3. The totals alone cannot tell us which occurred.

Within a tariff line and one recorded origin, use the customs value divided by its reported quantity. This is an average across potentially different buyers, grades, contracts and products. Customs value excludes US import duties. The [St. Louis Fed](https://www.stlouisfed.org/on-the-economy/2026/feb/us-import-price-dynamics-2025-tariffs) also distinguishes changes in which origins supply a product from changes within origins. Our tests count physical lines and signs. They do not construct a price index.

On any line with positive quantities Q and Q′, if Q′ ≤ 0.9Q and V′ > V ≥ 0, then V′/Q′ > (10/9) V/Q. The average value per reported unit must rise by more than 11.1% when V > 0. That result alone says nothing about a change in the price charged by a particular firm.

## Revalue actual quantities

This part was added **after** scoring. For each line where value rose, take every origin present in 2024. Multiply its 2025 quantity by its own 2024 average unit value and sum to get F. An exit contributes zero. New origins have no earlier unit value. Call their actual 2025 value E. Define W as the sum of the changes in average unit value for continuing origins times their later quantities. All the following comparisons are within one product. All 296 cases had coherent positive quantities and values, or paired zeros, at each origin.

The identity is V′ = F + E + W. Compare against 2024 total V in order. Count each product once.

| First calculation that gives higher nominal value | NO | KG |
| --- | ---: | ---: |
| Old unit values alone, F > V | 132 | 45 |
| Need the actual contribution of new origins as well, F ≤ V < F + E | 14 | 17 |
| Need higher average unit values within some continuing origins, F + E ≤ V < V′ | 44 | 44 |
| Total | 190 | 106 |

The first row has a testable implication. Since the total quantity fell even after adding entrants, the original origins' quantity fell. If the value of those units alone still rises at unchanged origin averages, at least one expanding origin must have had a higher initial average than some declining origin. This conclusion holds even if other expanding suppliers had lower averages.

The rows describe the sufficiency of inputs to one calculation. They do not isolate causes. A new origin could represent a tiny shipment. Indeed 185 and 99 cases have at least one entrant. Of the five and seven lines with no entrant, two and six need a rise within continuing origins.

## How fragile are the earlier averages?

A few earlier units may be an unreliable guide to a much larger order. Repeat the first row with each origin's later quantity capped separately at k times its earlier quantity. Drop new origins throughout and give no credit for the clipped quantities elsewhere. The 25%, doubling and quadrupling cases are sensitivity checks. There is no evidence here that these are factory capacity limits.

| Maximum quantity per established origin | NO still above V | KG still above V |
| --- | ---: | ---: |
| Same as before | 0 | 0 |
| 1.25 times | 13 | 4 |
| Twice | 51 | 15 |
| Four times | 85 | 24 |
| No ceiling | 132 | 45 |

At twice the earlier volume fewer than half the original reversals in either first-row calculation survive. Other explanations remain possible. To distinguish a genuine price increase from a shift to higher-grade products, obtain matched model specifications, contracts and invoiced quantities. To distinguish imported assembly from domestic production, add plant and component records. The [Korean fuel comparison](../trade-stop/refiners.md) offers a separate case of opposite signs for revenue measures and physical flow.

## Verification

[UnitValues](../../proofs/ResearchLab/Economics/UnitValues.lean) proves the inverse quantity bound, two examples of the same aggregate pattern, the accounting threshold for W, the necessary increase in at least one continuing origin, monotonicity in the cap and the gaining-versus-declining pair. [Studies.Reallocation.composition and value_ceiling](../../proofs/Studies/Reallocation.lean) apply the results to falling totals with nonnegative entrant quantity and to the counts. [CheckReallocation](../../proofs/CheckReallocation.lean) verifies the counts used in those inequalities. [Replay](README.md#replay) computes F and W with rational arithmetic and checks reconstruction on every selected line.
