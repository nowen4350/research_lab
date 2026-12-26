# Could a smaller summer plan cover more gas demand?

## What is known

This is a retrospective test of [the physical condition for refusal](power.md#when-both-can-happen) in one actual dispute. [Gasum rejected a change in payment terms](https://www.gasum.com/en/news-and-customer-stories/news-and-press-releases/2022/gasum-takes-its-natural-gas-supply-contract-to-arbitration/). [Gasgrid reported that deliveries through Imatra stopped on 21 May 2022](https://gasgrid.fi/en/bulletins/gas-supplies-through-the-imatra-entry-point-have-been-stopped/). It also said the system was balanced and cited the connection from Estonia. That is one observation, with no guarantee about subsequent loads.

[Gasgrid's 16 May bulletin](https://gasgrid.fi/tiedotteet/the-supplementary-document-on-technical-capacity-of-balticconnector-interconnection-point-in-the-summer-2022/) gives two schedules for entries into Finland in GWh per gas day. The published schedule is 65.4 for 1–19 June, 45.6 for 20–30 June, 12 for July and 65.4 for August. Its July figure is conditional on inflow through Värska, which connects Estonia and Russia. The plan for a disruption at third-country entry points is 40.56 every day. It allows changes to maintenance. The latter schedule totals 3,731.52 GWh against 4,143.60. The smaller total could still fit more of the same load. Neither calendar is guaranteed physical supply.

**Disclosure before scoring.** We know the dispute, suspension, later contract termination, the operator's statement above, later plans for an LNG terminal, the possibility of fuel switching and reduced use, the two schedules and a February 2022 chart excerpt. Searches included snippets about the summer, later capacity and annual reports. We downloaded the notices, a company report, the data index and ENTSOG point metadata. We have not fetched the consumption workbook or period flows and have not inspected the daily summer values or scored these predictions. The comparison years are historical. This is a test of the daily consequences of the published schedules, not a contemporary forecast.

## Frozen comparison

Use all 92 dates from 1 June through 31 August in both 2021 and 2022. No date shifts or weather corrections. The first source is Gasgrid's [Gas consumption in Finland workbook](https://gasgrid.fi/en/gas-business/transparency-and-market-information/) as linked on 26 December 2026. Use daily total consumption reported for the Finnish gas network. If only hourly consumption is given, aggregate by its gas days using the operator's convention. Document the published scope, timestamps, precision and any parsing change. Use reported units converted to kWh, round daily totals half up to the nearest kWh, test strict inequalities and count equality as covered. If the workbook lacks a period, look for another dated Gasgrid copy of the same series. No replacement by billed volumes, annual averages or imports. Unresolved duplicates or missing days make the affected decision unresolved.

Call the May published calendar P and the contingency S. Hold demand fixed within a comparison and cap usable delivery on each day by the relevant calendar. Set other supply, opening stocks, storage and substitution to zero. Unmet demand cannot be served later. Score three predictions independently.

1. **Cover.** S covers every day of reported 2022 summer use. It fails on at least one day of 2021.
2. **Reversal.** P offers more than total summer use in 2022, yet leaves strictly more cumulative unmet demand than S in 2022.
3. **Use.** At least one July 2022 day of recorded physical entry through Balticconnector into Finland exceeds 12 GWh. Use ENTSOG physical flow from Gasgrid at the entry point. A recorded exceedance suffices. A negative verdict needs all 31 observations. Do not substitute nominations, allocations or a capacity notice.

The [scoring code](summer.py) and [prediction digest](summer-lock.json) are committed before downloading outcomes. The small number of related comparisons has no sampling interpretation. The first two use observed, potentially curtailed consumption, not unserved demand. The third tests use of the line independently of consumption. The chronological evidence can establish a refusal followed by a cut. It cannot show why the buyer refused, that acceptance would have restored supply, that a replacement was independent of Russian inputs or that a particular customer was made whole.

## Challenges

Recalculate with July set to zero in the unchanged maintenance plan and with the earlier load year. Find the smallest opening inventory and tank capacity allowing each fixed load to be served with freely reducible inflow, lossless storage and no terminal requirement. Check the result by replaying physical inventory. Report the first failure and the minimum constant rate for daily coverage. Inspect changes to the calendar and other inputs before interpreting the actual flows. Any additional years or alternative measures are exploratory.

Budget one workbook, two calendar years, one cross-border series and supporting documents on the dispute and operational dates. Keep inputs private. Publish aggregates, assumptions and the exact replay. The [broader question](../../frontier/questions.md#worlds-power) needs separate evidence about changes in software and the owners of capital.
