# Does the larger production base stay larger?

27 December 2026 UTC. Retrospective test of a proxy for the reach of a common upgrade. A production baseline can predict units potentially exposed. No output change in this test will be attributed to AI. We need active lines, the same definition of a completed vehicle in both markets and an equal gain per unit to read the predicted ordering as an advantage.

## Prior information

I selected Toyota including Lexus, Honda automobiles and Nissan after seeing the calendar 2023–25 production figures, with both countries reported by each group. The pooled 2025 gap is small relative to national production. I have seen recent industry narratives and the annual figures linked below. I have not pulled their 2026 production tables. These observations are public, so prior indirect exposure is possible. No random sample, no independence between the firms and their pooled outcome.

## Frozen comparison

Use January through October 2026 production in vehicles, by place of manufacture. Use the companies' October releases and cumulative columns or a sum of monthly observations for the same period. Exclude Toyota's Daihatsu and Hino. If a cumulative figure is unavailable after checking the official sources in English and Japanese, move all three to January through September, then to January through June. If missing there, score the available cases separately and discard the pooled result. Preserve any discrepancy with prior vintages. A missing cell never counts as zero.

The [signed inputs and predictions](automakers-lock.json) give each pair in US, China order. The scale forecast holds each 2025 annual level fixed. The trend forecast adds half the change in level since 2023 to each 2025 level. A common fraction of the year cancels from the forecasts of China's share. Pool by summing levels across groups before division. No refitting to the test period.

Primary loss is absolute error in China's share of the two-country pooled output. The smaller error wins. Secondary checks are mean absolute share error for the three individual firms, each with one vote, and who led for each firm and for the pool. An observed tie is a hit only for a forecast tie. No inferential probability. Keep rank and distance separate. A different result after dropping a firm is evidence of sensitivity.

## Sources

[Toyota workbook](https://global.toyota/pages/global_toyota/company/profile/production-sales-figures/production_sales_figures_en_202512.xlsx) production by country, US and China rows, [Nissan 2024](https://global.nissannews.com/en/releases/nissan-production-sales-exports-dec-2024) and [2025](https://global.nissannews.com/en/releases/nissan-production-sales-exports-dec-2025) production tables, Honda automobile production tables for [2023](https://global.honda/en/newsroom/news/2024/c240130eng.html), [2024](https://global.honda/en/newsroom/news/2025/c250130aeng.html) and [2025](https://global.honda/en/newsroom/news/2026/c260129eng.html). Honda rows transcribed from public web results after direct archive requests returned HTTP 403. The committed digest covers the inputs and predictions. The values and document versions will be rechecked separately.
