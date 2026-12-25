# Do other suppliers cover a loss?

Historical predictions recorded December 25, 2026. These are comparisons inside two past disturbances, without a causal identification claim. Four decisions share observations. Freeze them before fetching the outcome files. No search over months. A pass means the entire corresponding prediction in the [scorer](predictions.py) survived. The cutoffs are judgment calls chosen to separate a large fall, half replacement and near-normal total flow. They have no sampling interpretation.

## A trade interruption

We know [annual levels and a shift toward Thailand](../leverage/cooling.md) and the public timing of the [April and May 2025 tariff changes](https://www.whitehouse.gov/briefings-statements/2025/05/joint-statement-on-u-s-china-economic-and-trade-meeting-in-geneva/). We piloted January 2023 only. The supplier mix suggests that the alternative equipment trade could already be growing. Compressor destinations and uses are more varied. This comparison does not establish passing a tariff through to a particular buyer.

Use [UN Comtrade](https://comtradeplus.un.org/) monthly US imports (reporter 842, H6, partner world and 156, partner2 world, all modes and procedures). Use reported unestimated integer quantities in unit code 5. Use primary qty only. Require one row per product, month and partner, all months, and consistent totals. Compare **May through July 2025** summed against the same months of 2024. For each product let L be the loss from China and G the change from everyone else, calculated as world less China on each side.

1. **Equipment.** HS 841510. China volume drops below 70% of prior volume and G covers at least half the loss.
2. **Transfer.** HS 841430 has a smaller G/L than equipment. Require both L positive. The products overlap only in possible use. No bill of materials joins them.

## The Iran disruption

We have read [IEA's April report](https://www.iea.org/reports/gas-market-report-q2-2026/executive-summary) about late February disruption, the LNG supply loss and earlier growth. We know this is a major event. We inspected the Eurostat catalogue dates and the January–February 2024 schema. We have not inspected the target observations. Stocks and competing demand could prevent full physical replacement. Higher competing supply or a weak comparison period could give the opposite reading.

Use [Eurostat NRG_TI_GASM](https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_gasm/default/table?lang=en). EU27_2020 imports, G3200 liquefied natural gas, TOTAL and QA, TJ_GCV. Read values in thousandths of TJ, keep flagged published numbers and report the flags. Compare each 2026 window with the same months of 2025. Use Qatar as the named source. Do not add UAE or any other source to Qatar.

3. **LNG.** In April through June Qatar volume falls below 30% of the prior year. Supply from everyone else increases but offsets strictly less than all that loss.
4. **Recovery.** In August through October the total LNG year-on-year ratio exceeds that in April through June and reaches at least 95%. These are flows. A normal month does not erase a cumulative shortfall.

A missing, invalid or duplicated required count, an unavailable denominator, or an unmet support requirement leaves that decision open. Require coverage of both partners in both years even for the total comparison. Otherwise a violated prediction fails. Explore longer windows, pre-trends, composition, gas in other forms, inventories and seasonal placebo years separately. Use no forecast to fill a gap.

## Budget and record

Budget at most 90 monthly trade downloads, the four monthly Eurostat gas tables, and one primary test per decision. Keep release dates and all raw inputs private with public digests. [Decision and protocol digests](windows-lock.json) cover exact source bytes. Independent empirical tests of physical adaptation can motivate simulation ranges. None represents a permanent zero-trade regime.
