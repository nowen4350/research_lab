# Does a net robot exporter still need foreign machines?

**Yes, in the narrow sense that China exported more items and more weight while still importing 42,563 tonnes in the same two customs categories.** Japan supplied 87.36% of those imported kilograms. That is observed sourcing. The trade figures alone place no positive lower bound on irreplaceable supply.

[Predictions](trade-plan.md) · [Receipt](trade-lock.json) · [48 input hashes and exact queries](customs-files.json) · [Results](robot-trade.json) · [US and Chinese users](fleets.md)

## Frozen test

Seven judgments were frozen in Git in `927621b` before extracting the physical numbers. The [plan](trade-plan.md) lists what I had already read, including [a UIBE summary by value, pp. 2, 4 and 6](https://delab.uibe.edu.cn/docs/2026-01/7cc54c4de7f648bf9e3c720469268314.pdf#page=2). These were already public data. The check is retrospective.

Use [UN Comtrade](https://comtradeapi.un.org/) annual HS 2022 reports for 2025 and pool 842870, industrial robots for handling, and 847950, the residual industrial robot category. See [US tariff schedule, pp. 49 and 112](https://learning.usitc.gov/hts-docs/documents/Chapter%2084.pdf#page=49) and [Japan Customs, Q30, p. 4](https://www.customs.go.jp/zeikan/seido/classification/hs2022_FAQ.pdf#page=4). Dedicated welding and other classified machines escape this screen. Include all trade in the selected headings, including re-exports. Require unit 5 and integral item counts for quantities, net weight for kg and explicit false estimation flags for the measure on every required row. Preserve missing cells.

| Call | Result | Evidence |
|---|---|---|
| China exports more items than it imports | Pass | 196,249 vs 84,209 |
| China exports more kg | Pass | 54,283,739 vs 42,563,222 |
| Chinese import kg below twice US import kg | Open | US mass incomplete |
| Japan supplies over 25% of Chinese import kg | Pass | 37,184,456 of 42,563,222 |
| Japan supplies over 25% of US import kg | Open | US mass incomplete |
| China supplies under 15% of US import kg | Open | US mass incomplete |
| Both Japanese export mirrors within 20% of recipient kg | Open | Japanese and US mass incomplete |

**Three supported, four open.** No combined accuracy estimate. The missingness is concentrated by country and measure. For US 842870, even 16,418,188.623 kg at world level and 8,453,279.607 kg from Japan carry estimation flags. For US and Japanese 847950 the relevant weights are absent. Using US import **items**, Japan accounts for 22.15% and China for 12.85%. Using reported values, the corresponding shares are 33.28% and 5.77%. The Japanese share crosses 25% just by changing units. Neither scores a weight claim.

## Where the surplus comes from

Exploratory split, China as reporter. One tonne equals 1,000 kg.

| Code | Imports, items | Exports, items | Net exports, items | Net exports, kg |
|---|---:|---:|---:|---:|
| 842870 | 11,968 | 61,310 | +49,342 | +24,121,179 |
| 847950 | 72,241 | 134,939 | +62,698 | **−12,400,662** |
| Combined | 84,209 | 196,249 | +112,040 | +11,720,517 |

For 847950 an average imported item weighs about 578 kg against 218 kg exported. Neither mass nor headcount is an output-equivalent robot. In that category alone Japan supplies 36,901,187 kg of 41,784,342. The unusual 842870 import composition also matters. Japan accounts for 96.18% of its items and 36.37% of its mass. No inference about accuracy, payload, control software or quality follows from weight alone.

History is selective. Japan's share of Chinese import counts was 84.56%, 86.58%, 86.79% and 89.36% over 2022–25. Its share of supported kilograms ran 83.38%, unknown, 83.52% and 87.36%. China's pooled trade balance by value turns positive in 2024, but the earlier export item series fails the stated support rule in each of 2022–24. We cannot date a switch in the physical balance using these results.

## A bound on the mirror discrepancy

Compare each recipient's Japan-origin imports with Japan's exports to that country. All following comparisons are exploratory. Define discrepancy as exports less imports, divided by imports. Reported values are only a diagnostic. Valuation conventions can differ.

| 2025 | Import 842870 | Import 847950 | Export 842870 | Export 847950 | Item discrepancy | Value discrepancy |
|---|---:|---:|---:|---:|---:|---:|
| China | 11,511 | 63,742 | 873 | 62,281 | −16.08% | −9.79% |
| US | 30,786 | 9,319 | 908 | 22,479 | **−41.69%** | **−1.35%** |

For the US, $486.153 million reported as imports and $479.611 million as exports look quite close. A one-to-one count match inside codes can cover only 10,227 items. **At least 13,160 items would have to change categories just to match every Japanese export. Even then 16,718 of the 40,105 US imports remain unmatched.** In China, all 63,154 Japanese exports can fit without any code changes and at least 12,099 imported items remain unmatched.

Write the two import counts as `a,b`, the exports as `c,d` and the maximum number permitted to switch categories as `r`. The largest possible match is

```text
min(a + b, c + d, min(a,c) + min(b,d) + r).
```

First pair all same-category items. Any matchable leftovers run in only one direction across the two categories. Pair up to the allowed number of those too. This attains the upper bound for any nonnegative integer counts. The extreme assumes every item in a code could be the same product, no matter the firm or time within the year. The [general proof](../../proofs/ResearchLab/Economics/Reclassification.lean) gives `limit`, `sharp` and `possible`. The [application](../../proofs/Studies/RobotTrade.lean) gives `minimum`, `unpaired` and `china`. [Brute force](test_robot_trade.py) checks 5,625 small budgets and reports.

The US item discrepancy was −31.67% in 2023 and −48.57% in 2024. China's was −17.17% and −24.74%. A Japanese handling count in 2022 is estimated. Origin and destination conventions, intermediate countries, bundles, different shipment years or headings outside the pair could account for gaps. The bound holds within these two reports. It cannot diagnose deception, identify transshipment or support claims about ownership. Compare [earlier mineral mirrors](../continuity/weights.md) and [component flows through Vietnam](../reallocation/diversion.md).

## Why no import penetration ratio?

If every incoming US customs item had to be installed or exported as one robot that year, then even allocating every installation and export to imports leaves **123,555 items**, 68.23% of imports, without either use. The calculation is 181,099 imports less 19,116 exports and 38,428 installations. This conflict with the simple mapping persists with any nonnegative extra domestic supply.

For China, [the preliminary NBS table](https://www.stats.gov.cn/english/PressRelease/202601/t20260120_1962350.html) gives 773,074 sets produced by the covered enterprises. See the rounded [annual report](https://www.stats.gov.cn/english/PressRelease/202602/t20260228_1962661.html) and [Chinese summary](https://www.stats.gov.cn/sj/sjjd/202606/t20260604_1963888.html). Add 84,209 imports, subtract 196,249 exports and 354,226 installations. The residual is **306,808** under a common unit and scope. The [accounting proof](../../proofs/Studies/RobotTrade.lean) checks the arithmetic under that premise. The residual could reflect inventories, coverage, parts, definitions or timing. It is no estimate of a national stockpile. [JARA's 2025 survey, p. 1](https://jara.jp/e/data/dl/year/IR_CY2025_e.pdf#page=1) includes dedicated types and shows 173,323 exports, versus 135,866 in these customs categories. That is a further warning about scope.

The strongest next check would follow an exporter and a receiving site across the year boundary, with packing units, origin, model identifiers, dealer inventory and commissioning dates. Assign a source to an at-risk production line only after linking an indispensable input, a service deadline and suppliers' simultaneous replacement offers.

## Replay

[Scoring code](trade_calls.py) and the [frozen plan](trade-plan.md) are hashed into the receipt. [The rebuild](robot_trade.py) checks 12 primary and 36 historical requests, 2,571 records including world totals, customs and partner dimensions, unique partners and the preview row ceiling. Each aggregate stores status flags and quantities scaled by 1,000, so kilograms are represented as grams. The world aggregate may be computed even when the particular measure has no estimation flag set to true.

The partner-sum diagnostic allows estimates and needs like units and complete reported rows. Of 48 tables it is available for 47 item totals, 34 weights and all 48 values. Respectively 2, 7 and 12 differences are nonzero. The largest absolute differences are 0.001 item, 5 grams and $0.004. Internal addition cannot catch disagreements between countries. [Run the study checks](README.md#checks).
