# Do US and Chinese computer services meet mainly in third markets?

27 December 2026 UTC. The [WTO and OECD December announcement](https://www.wto.org/english/news_e/news26_e/serv_21dec26_590_e.htm) describes a new 2005–25 BaTIS release. I have seen the general methodology and codebook (marked December 2025), no BaTIS amounts for these tests. A [bulk download](https://www.wto.org/english/res_e/statis_e/trade_datasets_e.htm) has started. I have already seen US software, cloud and other computer service accounts, including several 2025 country pairs, Chinese headline totals under two definitions and broad regional descriptions in the WTO release. This is a retrospective comparison. The full reconstruction can use later information to fill earlier gaps.

## Population and observability

Use the WTO BPM6 download, computer services SI2 and, only for comparison, broader intellectual-property charges SH. Use Balanced_value in current USD millions. Match exports of US and CN to the same third destination. Keep economies of type c in the supplied code list, excluding US, CN and the ROW aggregate. Keep Hong Kong and Macao separate. Exclude EU aggregates and the world. Direct sales use the two flows between US and CN. Treat an absent bilateral cell or a negative or unavailable main value as unsupported and count it. Require at least 180 common third destinations and both positive direct flows to score a year. Require the same population across years or categories by intersection.

For each third market j the two values are u and c. Sum min(u,c) across markets for dollar overlap. Also divide each exporter’s vector by its own sum before taking minima to measure geographic overlap on a zero-to-one scale. Neither implies products can substitute. For the reporting diagnostic, require a reported export or reported matching import on **each** supplier side, including an explicit numeric zero as a report. The weight uses the balanced pair minimum, even when a reported amount differs. A balanced mirror is a construction and cannot independently validate a flow.

## Four calls

1. In 2025, dollar overlap exceeds ten times US sales to mainland China in SI2. Ten is a chosen scale for a substantial third-market effect.
2. Normalized SI2 overlap exceeds one half in 2025.
3. Normalized SI2 overlap is higher in 2025 than in 2015.
4. Less than half the 2025 dollar overlap has a report for both supplier sides as defined above.

Check the SH comparison, final unbalanced estimates, earlier years, India, geographic concentration and results dropping any one market as explorations. No tests of a joint null. Check that the download covers 2025 before scoring. An older release leaves these calls open.

## Would this have selected the right markets to review?

Before inspecting the later values, select up to ten common destinations by 2020 minimum dollars. Compare with ten selected by 2020 US sales alone. Use descending values and ascending country codes to break ties. Base eligibility requires both balanced export amounts and positive total SI2 imports for the destination from world, with each bilateral amount between zero and total. Use published world imports if available, otherwise sum all individual exporter rows including ROW, excluding the importer itself and aggregates. Check totals against the sum where possible. Archive a digest of both lists and their inputs in Git before scoring. Historical information already visible includes some related US releases, so the exercise tests a frozen rule on revised data, with no claim of a real-time information set.

For each destination with u and c in both years define U and C as the respective shares in total destination SI2 imports, and D as total import value in 2020. Score the simultaneous fall in US share and rise in Chinese share, scaled to the original market.

```text
D × max(0, min(U_2020 − U_2025, C_2025 − C_2020))
```

**Prediction**. The ten overlap selections capture a strictly larger sum than the ten largest US markets. Missing selections in the outcome year, fewer than ten eligible markets, fewer than 180 paired outcomes or zero total score leave this call open. Report captured shares, the best ten with hindsight and the difference. Nothing here identifies a transfer of customers, a quantity, a change caused by AI, an owner or a probability of future conflict. The same outcome can follow from changes in prices, reporting or other suppliers.

Test sensitivity to alternate budgets, earlier periods, the reverse direction, dropping one market and imposing actual reporting support. Check the 2025 reference against the [national accounts comparison](payments-plan.md) separately. One answer can be driven by measurement choices. A firm- or product-level follow-up would need receipts at the final customer, a cost change and actual changes in buying behavior.
