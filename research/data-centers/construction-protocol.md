# Three separate forecast checks for 2027

Frozen on December 22, 2026, after exploratory comparisons on past data. [Predictions and file digests](construction-lock.json) refer to the original files at the pinned release. Preserve the [earlier tests](targets-protocol.md) unchanged. The three outcomes have different units and populations. Score each separately, using no observations from one to fill missing data for another.

For each observation, save the URL, date, release identifier, units, archived bytes and SHA-256 before scoring. If the first eligible release is unavailable, document that fact and take the first later comparable release available by December 31, 2028. If none is available, report unknown. Preserve first readings and show revisions separately. Do not refit.

## Newly operating US buildings

The point prediction is **23.464 GW** of gross new facility capacity. Score absolute error against a round **30.000 GW** benchmark in the same units. The smaller error wins. A tie is inconclusive. Report separately whether the outcome reached 30.000 GW. Also show the secondary persistent and recovery cases, 21.806 and 28.868 GW. The scenario solved to equal 30 GW is excluded from scoring.

Use the first post-2027 [Cleanview](https://www.cleanview.co/data-dictionary/cleanview-data-dictionary.pdf) release with comparable full-calendar-year US building data, using its reported aggregate if it matches this definition. Count each distinct building first reported in service with operating year 2027 once, at that release's whole-facility MW including overhead. Require operating status. Exclude future dates, plans, canceled projects, campus totals duplicating buildings and earlier openings. Retain new entries absent from the 2026 tracker. Check tracking scope, missing facility ratings, duplicate identities and any changes in definitions. Ambiguous or unbounded totals leave the comparison unknown. If the published number is rounded, report the rounding interval and withhold any verdict that changes inside that interval.

Net change in the stock of operating buildings includes revisions, closures and discoveries. Do not substitute it, estimated IT capacity, electricity demand or generator starts. The reference level is a stress benchmark. Other forecasts may count different events.

## Total US net generation

Compare **91.881 TWh** with **115.554 TWh** of additional national net generation. Use the first [EIA Monthly Energy Review Table 7.2a](https://www.eia.gov/totalenergy/data/browser/?tbl=T07.02A) release reporting both annual ELETPUS values for 2026 and 2027. Subtract the 2026 value from 2027 in the same edition, converting million kWh to TWh by dividing by 1,000. Both years have 365 days. Score absolute errors before the delivery allowance. The adjustment wins only if it strictly beats the unadjusted list. Report a tie separately. A generation miss can reflect changes in dispatch as well as the fleet.

## One utility's coincident peak

Use the first July 2027 NOVEC coincident peak specified in the [original protocol](targets-protocol.md#novec-data-center-demand-at-the-july-2027-peak). The added compound-growth forecast is **2,440.34 MW**. Count a win only if its absolute error is strictly smaller than both 2,316 and 2,555 MW on that same outcome. This separate check cannot change the original two-way result.
