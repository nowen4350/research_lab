# Does conditioning on large declines explain the result?

Exploratory comparison added on 25 December 2026 **after** scoring the [five original predictions](protocol.md). We know all those results, including the 2023–25 data. In the two unit groups, 74% and 69% missed the half-replacement mark after a large decline. That calculation selects a falling component of the sum. A similar rate might be normal in years without the 2025 disturbance.

## Comparison set

Use the ten preceding May–July windows, 2015 through 2024. Keep the pandemic and earlier tariff years. Use the identical [rules](offset_rules.py) for each target year t with t−2 and t−1 as references. Use general imports, the same quantities and exclusions, the same short descriptions within each comparison and the same 2024-to-2025 calculation as the main study. Roll the screen using only the two preceding years. No inference of a common ten-year product definition.

Use [Census](https://www.census.gov/foreign-trade/data/IMDB.html) April and July archive differences each year and December reports to check persistence. Check detail totals against the commodity file each time. Document format changes. If an archive cannot be verified, list the missing comparison and do not rank 2025 against a complete decade.

## What would distinguish the mechanisms?

- First use **all** high-exposure lines with a measured outcome. Report the fraction with a large China decline, the fraction of those with less than half offset, and the product of the two rates. This last number measures how often both happened, without conditioning on a decline. Compare each 2025 rate to the median and maximum of the ten annual rates. Repeat the last comparison giving every unmatched forecast in 2025 a favorable outcome and every unmatched earlier one an unfavorable outcome. Show the two contributions to the change from 2024, splitting the interaction equally.
- Report annual persistence among lines with less than half offset and the share of high lines with **all three** outcomes. Give ranges if observations are missing. Keep counts separate from kilograms.
- As a control for general import volatility, take low-China lines, select the largest other origin in the base window (smallest Census code breaks a tie), and apply the same exposure and decline rules to that origin. Match exactly within year, four-digit heading, unit and origin share band [25%,50%), [50%,75%), [75%,100%]. Within each cell, weight controls to the count of exposed lines and give every matched exposed line one vote. Report coverage, each rate and the difference for the joint outcome. A control may still buy Chinese inputs or face its own shock.
- Compare the original five decisions across years. Keep results with small denominators visible. The original joint cutoff applies only to the original five decisions. No new decision or truth threshold.

This is a historical benchmark. Repeated lines, overlapping windows and common policies prevent treating years or lines as independent experiments. A large difference can reflect selection, import timing, demand, reporting or country composition. A positive result would still require plant and order evidence to infer lost production.
