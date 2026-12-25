# How much can the other origins deliver?

**Historical shipments can overstate simultaneous supply and understate expansion.** This note compares forecasts made before scoring with an exploratory accounting of how successful substitutions happened. All quantities are within one US tariff line in May–July. NO and KG count lines in separate item and kilogram groups.

[Main results](README.md) · [Plan](protocol.md) · [Calculations](adjustment_panel.py) · [Record](results.json)

## The forecast failed

Predict capped retention, min(1, later total / 2024 total). Each line gets one vote. All scenarios except the unchanged order start by retaining half the 2024 China quantity. That one-half choice is a stress assumption. It was never fitted to the realized decline. Score **all** matched high-exposure lines, including those with rising Chinese shipments.

| Rule for remaining origins | Mean absolute error in points, NO | KG |
| --- | ---: | ---: |
| Entire order unchanged, including China | 21.825 | 20.777 |
| Keep 2024 outside volume | 22.153 | 24.199 |
| Add 25% to 2024 outside volume | 20.285 | 21.556 |
| Take the better aggregate year, 2023 or 2024 | 20.012 | 21.913 |
| Add each origin's own better year | 19.463 | 20.780 |

The last rule needed to improve on both the fourth and first rows by one point separately in both groups. It missed against the aggregate year in NO. In KG it tied the unchanged order to two decimal places and lost on the frozen six-place comparison. [Paired heading resampling](README.md#what-can-change-the-answer) gives gains over the aggregate year of 0.24–0.84 and 0.84–1.43 points. Against the unchanged order the ranges are 1.03–3.74 and −1.14–1.14. A low mean absolute error can coexist with poor decisions about a particular missing component.

### Why the best years can mislead

For two origins, suppose one shipped 100 then 10, while the other shipped 10 then 100. Each year totals 110. Combining their best years gives 200. Generally let A and B be two origin vectors. The amount added by taking each origin's maximum instead of the better aggregate year is **exactly the smaller of gross increases and gross decreases**. The two choices agree exactly when all changes have the same weak sign.

The median addition, before capping, was 3.57% of total 2024 imports for NO and 4.17% for KG. Capping at the order left different forecasts for 1,642 of 2,012 and 1,279 of 1,758 lines. A higher forecast improves absolute error exactly when actual capped retention exceeds the midpoint between forecasts.

## Which successes depended on new volumes?

Exploratory. Condition on the realized loss L from China, keeping China shipments at their observed 2025 level. Let B be the 2024 quantity from elsewhere and Z the corresponding 2025 amount. A recovery means **2Z ≥ 2B + L**. This is a half-offset standard. The forecast above fixes the hypothetical China loss before seeing it. This diagnostic uses the loss that happened.

| Among lines with a large decline | NO | KG |
| --- | ---: | ---: |
| Total | 1,077 | 919 |
| Could clear half at the sum of separate historical peaks | 348 | 363 |
| Actually cleared half | 276 | 283 |
| Both | 143 | 158 |
| Could have cleared it at those peaks, fell short | 205 | 205 |
| Cleared it even though those peaks were insufficient | 133 | 125 |

In the last row **at least one origin delivered more than in either reference window**. This could be an established origin shipping more, an entrant, a factory clearing stock or shipments diverted from another market. The records do not establish an increase in world production.

| Remove one contribution at a time from successful recoveries | NO of 276 lost | KG of 283 lost |
| --- | ---: | ---: |
| Cap each actual origin at its earlier peak, leaving unused allowances idle | 229 | 242 |
| Remove origins absent from both earlier windows | 29 | 53 |
| Remove origins absent in 2024 | 51 | 78 |
| Remove just the largest single origin's gain over 2024 | 209 | 200 |

The rows overlap. In the first row we clip what arrived. This is stricter than allowing reallocation across origins. A line can depend on an expanding origin even if a different origin once supplied the missing amount. The largest gain is a country total. A single country may have many producers.

### If more shipments become unavailable

Assume an additional fraction q of 2025 outside volume is lost and no one responds again. Half replacement survives exactly when q ≤ (Z − B − L/2)/Z for Z > 0. Of 276 NO and 283 KG recoveries, **198 and 225** survive a further 10% loss. **111 and 153** survive a further 25% loss. This is a sensitivity to access, independent of who interrupts it. Nothing in the calculation estimates a probability, a feasible geographic reach or an action by a government.

## A complete stop and a doubled order

Change both the population and the question. Take **every matched high-exposure line**. Exclude all direct Chinese quantities. Treat the earlier US import volume as the requirement. Keep deliveries elsewhere fixed at the stated reference, count at most one complete order per line and average over lines. Dollar weights, domestic output and buyer inventories are absent.

| Outside supply allowed | Mean filled, NO | KG | Entire order filled, NO / KG |
| --- | ---: | ---: | ---: |
| 2024 | 35.7% | 39.0% | 0 / 0 |
| Each origin's better 2023 or 2024 window | 50.9% | 55.7% | 239 / 243 |
| Observed 2025 | 41.9% | 47.5% | 166 / 214 |
| 75% of observed 2025 | 33.0% | 38.0% | 103 / 135 |
| Observed 2025 against **twice** the order | 23.2% | 27.2% | 49 / 69 |

In the first row zero full orders follows from the exposure screen. The last row divides each line by twice the reference quantity **before** capping. Extra shipments on one line cannot fill another. On a real order, parts within one code may also be incompatible. At the same time a firm might redesign or buy domestically. The table therefore bounds only the stated arithmetic exercise.

These estimates concern imported products selected for high exposure. The [national scenarios](../trade-stop/economy.md) cover domestic production and all final orders. Neither can substitute for a matched order book. [Evidence from Vietnam](https://www.federalreserve.gov/econres/notes/feds-notes/vietnams-export-boom-to-the-u-s-the-role-of-Chinese-firms-20260717.html) also cautions that a new origin can have Chinese ownership and input links. The calculations give no country-level discount for those unobserved links.

## Proofs and a test that could change the conclusion

[Simultaneous](../../proofs/ResearchLab/Economics/Simultaneous.lean) proves the excess formula, equality condition, the ceiling on clipped amounts and the excess required above old peaks. [Offset](../../proofs/ResearchLab/Economics/Offset.lean) proves the midpoint and tolerance rules. The [applications](../../proofs/Studies/Reallocation.lean) are `peaks_fail`, `enough_is_not_delivery`, `new_flow`, `observed_growth`, `additional_loss` and `twice`. All quantities use the same product, destination, unit and window within an inequality. [CheckReallocation](../../proofs/CheckReallocation.lean) reads the aggregate counts and exact scaled errors. Run the [full check](README.md#replay) to recompute them.

A better test would follow accepted orders by specification. Lock alternatives using demonstrated quantities at a common deadline, separate recoveries backed by new production from stock withdrawals and diversion, and compare out-of-sample absolute error with the unchanged-order and pooled-year baselines. A successful country-level substitution claim also needs access to the components that enabled it.
