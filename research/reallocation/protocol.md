# Which other origins can actually make up the gap?

Historical prediction plan, 25 December 2026. One comparison in [US Census general imports](https://www.census.gov/foreign-trade/data/IMDB.html). Use the identical calendar window, May through July, in 2023, 2024 and 2025. Retain the full 2025 year for one follow-up. The five decisions below use the [frozen rules](offset_rules.py). These are directional predictions on a finite file with practical cutoffs chosen by the investigators. No cutoff represents a confidence level.

## What is known

The spring 2025 changes in tariffs, the public reporting on [sourcing and prices](https://www.stlouisfed.org/on-the-economy/2026/feb/us-import-price-dynamics-2025-tariffs) and [foreign-owned plants](https://www.federalreserve.gov/econres/notes/feds-notes/vietnams-export-boom-to-the-u-s-the-role-of-Chinese-firms-20260717.html) are known. The [earlier study](../trade-stop/cooling.md) had already found 43% and 97% offsets in this period for two products. [Magnet counts](../leverage/trade.md) and [antimony trade](../continuity/weights.md) were also studied. Exclude their four-digit headings. Other prior reading can still influence the design.

We have seen the Census catalog, download locations, file sizes for selected months and the 2023–24 formats and aggregates. The January 2023 pilot is outside every decision. Do not download the 2025 Census files until the protocol, executable rule, reference files' digests and full prediction digest are committed. No claim that 2025 is unknown to the world or that this disturbance approximates a total trade stop.

## Frame and timing

- US ten-digit tariff lines in chapters 01–97 except chapter 93 and headings 2825, 8414, 8415 and 8505. Require an identical short description, code and first quantity unit in all four reference snapshots, April and July 2023 and 2024. Separate count (NO) and kilogram (KG). Do not pool physical amounts across tariff lines.
- Use general-import first quantities and customs values. Sum all subcodes and districts within country. Require complete reconciliation with the commodity file at each date before selection. Mainland China is 5700. Hong Kong, Macao and Taiwan remain separate. Absence within an otherwise complete code is a zero for that recorded origin. Absence of the entire line is unknown.
- Use July year-to-date less April year-to-date. Require at least 1,000 units or kg in each reference window. Exclude lines with negative origin quantities or values after differencing. A discrepancy can reflect a revision. No positive target-volume threshold. Require the same definitions and nonnegative differences in 2025, retaining counts of all unmatched forecasts. Retain a target with no December match in all comparisons except the follow-up.
- High exposure means at least a quarter of the 2024 volume from China. Low means at most 5%. Every line counts once in its own unit group except the heading test. A large decline in Chinese receipts means a loss of at least 30% relative to 2024 among high lines. We report this subgroup after the event as a diagnostic. The prediction errors use **all** matched high lines including those with rising orders.

## What was predicted

Write C and O for 2024 quantities from China and all other origins, with T = C + O. For a realized 2025 quantity T′, use retention min(1, T′/T). Delivering more than the order gets no credit above one. There is no assumption that a unit fits a specific buyer.

1. **Below half.** Among large declines from China, more than half the lines replace less than half the lost units with gains elsewhere. A fall elsewhere is a negative gain. Require a positive loss before dividing.
2. **Separate peaks.** Assume half of C remains. Add the sum, over all other countries, of each one's larger 2023 or 2024 quantity. Divide by T and cap at one. Predict that its mean absolute retention error beats **both** the pooled peak (larger of the two outside totals) and an unchanged full order by at least one percentage point. Also report unchanged outside supplies and a 25% expansion of O with the same China shock. Compare errors in percentage points rounded to six decimals. All five forecasts are fixed before outcomes. Adding individual peaks allows suppliers to regain their respective past volumes simultaneously. This is deliberately an optimistic comparison.
3. **Persists.** Among the below-half cases with comparable December cumulative data, strictly more than half retain at least half the May–July **total** quantity deficit in the year-on-year annual comparison. Test twice the full-year 2024 minus 2025 gap against the May–July gap. Annual improvements can come from orders before or after the window.
4. **Higher value.** Among high lines with total physical receipts down at least 10%, at least one in ten records a strictly higher nominal customs value in that window. Dollar values enter this sign test only as a separate measurement. No price, quality or revenue interpretation.
5. **Lower headings.** In at least 55% of eligible four-digit headings the median retention of high lines is strictly below that of low lines. Require both groups in the same heading and unit. Ties count against the prediction. Give every heading one vote.

Each decision must pass separately in **both** unit groups. With fewer than 30 observations in either tested denominator, mark open, except that 20 headings suffice per unit in the last comparison. Otherwise a miss in either group is a failure. No pooling of decisions into a success rate.

## Checks outside the five decisions

Compare direct monthly sums to differences of cumulative reports. Rerun with imports for consumption and with plausible alternative growth factors for the missing baseline. Compare holding the original product frame with selecting under the other definition. Report how often receipt volume had already moved before May. Show heading-level uncertainty in differences of errors and compare the same window a year earlier as a timing check. Keep the known air-conditioning lines as an external data reconciliation only.

The evidence can reject a proposed forecasting shortcut. It cannot identify plant ownership, lost retail service, new world output, inventory at the buyer or a causal tariff effect. A follow-up would link changed origin volumes to plant output and orders to other customers in the same physical specification.
