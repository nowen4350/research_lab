# Does a shutdown screen rank disruptions in a milder episode?

A retrospective check. We know about the 2025 tariff episode, earlier import scores and the [capacity study](doubling.md). The lab has seen the QPC workbooks, including selected material shortage responses for machinery and transportation, and some industry memory is unavoidable. Before calculating the comparisons below we saw the 2024 input results and scenario rankings, checked table layouts, downloaded the published outcomes and looked at series names. The files include revised history. This is a way to reject an easy transfer claim. There has been no 180-day complete shutdown to hold out.

## Freeze before scoring

Commit this plan, [loss rules](stop180_network.py), [comparison panels](stop180_screen.py), [predictions](stop180-screen.json) and [digest and input hashes](stop180-freeze.json) before computing the scores. Use no new fit to these outcomes. Everything outside this screen is exploratory.

Rank US manufacturing groups by descending modeled percentage of 180-day baseline output lost. The reference is the global stop, proportional deliveries, 15-day time step and pipeline, no newly qualified substitutes, origin-specific variants with aligned misses, 2024 US inventory proxies, transferred input ratings of one, no purchase-share floor and the study's foreign inventory proxy. Compare to the China share of the industry's goods purchases in 2024. Also show the direct-only loss rule and a sensitivity omitting inputs below 0.1% of output. Those two cannot rescue the reference.

## Tests

1. **Shortages.** Compare the change in the average percentage checking insufficient supply of materials in Q2 and Q3 of 2025 versus the same two quarters of 2024. Use Census Quarterly Survey of Plant Capacity Utilization Table 3b, equal quarters, 11 prespecified single three-digit matches. The denominator covers plants giving a reason. It is neither all plants nor an output share. Drop a group if any cell is unavailable. Use zero for a reported zero and the midpoint for a reported less-than interval. Keep the reported standard errors separate. Compare to the change in insufficient orders as a specificity check.
2. **Production.** Compare May–October 2025 with May–October 2024 in the Federal Reserve seasonally adjusted industrial production index. Score 100 times one minus the ratio of period means, uncapped. Use all 14 named series in the frozen file. The monthly window spans 184 days. There is no conversion from the index into individual units.
3. For each outcome count concordant distinct pairs. Give a tie on either side half a point. Every group has equal weight. A screen passes for that outcome only at 60% concordance or higher and strictly above the purchase-share comparison. Fewer than 9 or 12 matched groups respectively leaves the test open. Report the same comparisons for 2024 versus 2023 as a timing check and the change in concordance from deleting one sector at a time. No independent-pair standard errors. Both 2025 tests must pass to retain the simple transfer claim.

Tariffs, monetary and demand changes, plant closures, reporting changes, exchange rates, pre-buying and gross exports can all move these outcomes. A success cannot validate the level of the stress losses, isolate a causal effect or identify the actual critical component.
