# Who needs another buyer for Brazilian exports?

**The United States can change the bargaining picture without buying Brazil’s crop.** In 2025 China bought 79% of Brazilian soybean exports by weight. Moving a tenth of those shipments elsewhere would require a 37.5% increase in sales to Brazil’s other destinations. China replacing that same tonnage would require 29.0% more purchases from its other origins, rising to 67.3% if those extra orders cannot go to the US. This reversal survives the two countries' disagreement over tonnes shipped. Extra demand and spare supply are both unmeasured.

[Regional calculation](#the-regional-comparison) · [Physical test](#the-same-tonnes-on-both-sides) · [Inputs](buyer-inputs.json) · [Results](buyer-results.json) · [Graph](../../frontier/lineage/buyers.json) · [Replay](#replay)

## The regional comparison

[Congressional Research Service, May 26, 2026, pp. 37–38](https://www.everycrsreport.com/files/2026-05-26_R48960_9cac7363ea35c257024ccb874c1b0f522b993af9.pdf#page=42) shows the US ahead in total hemispheric goods trade. We reconstructed the 34 independent trading partners in Figure 5, including Canada and Mexico. We added each country's rows separately from the [US Census workbook](https://www.census.gov/foreign-trade/balance/country.xlsx) and [China's UN Comtrade return](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=156&cmdCode=TOTAL&flowCode=M%2CX&partner2Code=0&customsCode=C00&motCode=0&maxRecords=500). Sales and purchases are exports and imports reported by the power named, in billions of nominal US dollars for 2025.

| Partners | US sales | China sales | US purchases | China purchases | China less US purchases |
|---|---:|---:|---:|---:|---:|
| All 34 | 879.5 | 343.9 | 1,079.1 | 290.7 | −788.4 |
| Without Canada and Mexico | 208.6 | 206.8 | 162.9 | 229.0 | +66.2 |
| Also without Brazil | 154.2 | 135.2 | 123.0 | 112.8 | −10.2 |

Among the 32, the gap in sales is under 1%. The $76.3 billion difference in purchases from Brazil alone exceeds the $66.2 billion regional gap. The two exclusions are diagnostic, selected after reading the aggregates. They are not alternative definitions of the hemisphere. Figures include re-exports and do not measure domestic content. Both importers can have large interests in a producer even if they pay it similar amounts.

**Source check.** CRS used April trade releases. Its rounded $1.96 trillion of US trade, $877 billion of US exports and $292 billion of Chinese imports imply a purchase gap around $63 billion after the same exclusions. Direct summation avoids subtracting rounded totals. Revisions and country coverage can also matter. The share printed in the [CRS box](https://www.everycrsreport.com/reports/R48960.html#_Toc230694265) is difficult to reconcile. $636 billion divided by [China's reported $6.35 trillion](https://www.ndrc.gov.cn/fzggw/wld/zb/zyhd/202603/t20260309_1404067.html) gives 10.0%, compared with 13% in the text. The direct sums also give about 10%. We found no reconciliation for the larger share.

## The same tonnes on both sides

Take soybeans (HS 1201), iron ores and concentrates (2601) and crude petroleum oils (2709), three prominent exports. Use [Brazil's official net weights](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta) and [Chinese imports by origin](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=156&cmdCode=1201%2C2601%2C2709&flowCode=M&partner2Code=0&customsCode=C00&motCode=0&maxRecords=500). Suppose 10% of the 2025 Brazil-to-China flow must change destination. Hold total Brazilian exports and Chinese imports fixed, with a common year and product definition. Both sides have to replace the same tonnes.

| Product | Brazil to China, Mt | Share of Brazilian exports | Displaced, Mt | More to Brazil’s other buyers | More from China’s other suppliers | If no extra US supply |
|---|---:|---:|---:|---:|---:|---:|
| Soybeans | 85.43 | 79.0% | 8.54 | 37.5% | 29.0% | 67.3% |
| Iron ore | 294.51 | 70.8% | 29.45 | 24.2% | ≤3.01% | ≤3.01% |
| Crude oil | 44.17 | 45.0% | 4.42 | 8.2% | ≤0.84% | ≤0.84% |

Mt means million metric tonnes. The last column keeps the baseline US shipments. It excludes the US as a source of extra shipments to China. The percentages describe changes relative to existing trade with other partners. Existing trade is only a scale for comparison. An oil producer operating at full capacity could have no spare output even when the percentage looks small.

**Why the comparison flips.** Brazil sent 22.75 Mt of soybeans elsewhere. China imported 29.49 Mt from elsewhere, including 16.80 Mt from the US. Take away the US as an option for new orders and the comparison falls to 12.69 Mt. If the relative ability to expand is uniform, only 40.1% of that US contribution has to become unavailable to reverse the ordering. Equivalently, when a fraction w of the US base counts, the tie solves 12.690 + 16.801 w = 22.754, or w ≈ 0.599. This is a conditional threshold. It says nothing about how much US supply is actually available.

**Where the arithmetic survives.** For displaced tonnes D and existing flows A to other buyers and B from other suppliers, compare D/A with D/B. Changing any positive common D preserves the ordering. China records 82.33 Mt of Brazilian soybeans against Brazil’s 85.43 Mt. Using one tenth of the Chinese figure gives 36.2% versus 27.9%, or 64.9% without extra US supply, holding each side’s other flows fixed. Dates, destinations and statistical treatment can differ between reporters. The [UN copy of Brazil's own export report](https://comtradeapi.un.org/public/v1/preview/C/A/HS?period=2025&reporterCode=76&cmdCode=1201%2C2601%2C2709&flowCode=X&partnerCode=0%2C156%2C842&partner2Code=0&customsCode=C00&motCode=0&maxRecords=50) differs from the national bilateral data by less than 0.1% for each product. It is a second publication of overlapping data.

For soybeans the Chinese origin weights add to the world total. The world weight is missing in the ore and crude records. For other origins we omit seven missing and four estimated ore weights, and one missing crude weight. This puts a floor on reported alternative tonnage and hence a ceiling on the required percentage increase. The ceilings are rounded up. Grade, season, destinations, inventories, freight and vessel capacity can make tonnage unsuitable.

## A bargaining test

A US restriction can make the Chinese buyer more dependent on Brazil even if no US firm bids for a Brazilian cargo. A competing explanation is trade diversion. An established buyer of Argentine soybeans could accept Brazilian beans, freeing Argentina's cargo for China. This rearrangement needs no extra world harvest. A Chinese purchase restriction could also depress Brazilian prices without reducing annual export tonnage.

For the next disruption, identify the date when orders became constrained. Track origin, grade, delivery month, volumes, freight-adjusted prices and credible alternative offers before awards. Compare Brazilian sales to third countries against those countries’ displaced suppliers and subsequent shipments to China. An offsetting shift at stable delivered prices supports diversion. Unsold Brazilian lots or a persistent discount alongside stable Chinese replacement costs support buyer leverage. A rising Chinese premium alongside stable Brazilian receipts points the other way. Harvest shocks and withheld losing bids weaken identification. The [agreement review](hemisphere.md) uses the same distinction between eligibility and actual purchases.

## Replay

The [frozen comparison](../../releases/buyers-v1.json) records the input hashes and source tree. Use `just replay buyers-v1 buyers` or `just replay buyers-v1 buyers-data` with the archive.

Run `just verify-buyers` for the aggregate check, then `just verify-buyers-data .local` for eight archived inputs under `.local/hemisphere/buyers-v1/`. The [script](buyers.py) checks 34 partners, 622 Comtrade rows, 3,134 Brazilian export records across the three headings and the source anchors. China means partner 156, excluding Hong Kong. The US Census workbook reports values in millions. Its partner codes are mapped explicitly to UN Comtrade codes.

The [ledger](buyer-inputs.json) records the local searches. [Soybean price research](https://pubmed.ncbi.nlm.nih.gov/42195881/) and [iron ore network research](https://pubmed.ncbi.nlm.nih.gov/41875169/) are background. We took no elasticities or capacity estimates from them.
