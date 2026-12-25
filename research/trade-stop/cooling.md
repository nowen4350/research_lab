# How much cooling equipment would arrive on time?

**A sudden halt is much less disruptive in the 2026 import mix than in 2025, if it ends at the Chinese border.** Remove the Chinese share of January–October receipts and 86.44% of the 2026 import requirement survives, up from 69.86% in 2025. Lose another quarter of the other routes and the 2026 figure falls to 64.83%. This is a stress test of replacement **imports**, one item for one item. Domestic output, repairs and the installed base require [other evidence](households.md).

[Observed shifts](#what-changed-at-customs) · [Calendar](#when-the-extra-units-arrive) · [Thai factories](factories.md) · [Indirect participation](chains.md) · [National model](economy.md)

## What changed at customs?

US imports by reported partner. HS 841510 covers specified air-conditioning machines including self-contained and split equipment. HS 841430 covers compressors of a kind used in refrigeration equipment across multiple uses. A compressor entering separately is a different flow. We never add the two counts.

| January–October | 2025 | 2026 | Change |
| --- | ---: | ---: | ---: |
| 841510 worldwide | 8,303,440 | 8,456,127 | +152,687 |
| China | 2,502,737 | 1,146,882 | −1,355,855 |
| Thailand | 4,900,802 | 5,372,682 | +471,880 |
| Indonesia | 712,565 | 1,522,631 | +810,066 |
| All sources outside China | 5,800,703 | 7,309,245 | +1,508,542 |
| 841430 worldwide | 20,456,400 | 17,618,064 | −2,838,336 |
| Of which outside China | 16,750,079 | 15,545,926 | −1,204,153 |

Two different concentration answers follow. For 841510 the sum of squared partner percentage shares on a 0–10,000 scale rose from 4,468 to 4,558. **Among surviving sources** it fell from 7,293 to 5,855. Thailand's share of the remainder fell from 84.49% to 73.51%. A supplier country can include many factories, and [affiliated factories](chains.md) can span countries. These measures describe neither supplier counts nor independent capacity.

### Did substitution transfer from one part to another?

Two [historical predictions](windows-protocol.md) failed. We used May–July after the [spring 2025 tariff announcements](https://www.whitehouse.gov/briefings-statements/2025/05/joint-statement-on-u-s-china-economic-and-trade-meeting-in-geneva/) against the same months of 2024. We knew the [annual pattern](../leverage/cooling.md) and piloted a January 2023 file. Shipment timing, pre-buying and demand can move every term. No estimate here identifies a tariff effect.

| Items | Loss from China | Net gain elsewhere | Portion offset | Net change |
| --- | ---: | ---: | ---: | ---: |
| Equipment | 517,026 | 224,805 | 43.48% | −292,221 |
| Compressors | 588,706 | 571,055 | 97.00% | −17,651 |

China-sourced equipment fell from 1,100,215 to 583,189. Growth elsewhere fell short of the predicted half, with Thailand alone accounting for 195,644 of the net gain. We also predicted a smaller offset for compressors. Instead they nearly cleared the entire gap. One year later, the analogous equipment offset was 55.5% while non-Chinese compressor imports **fell** 374,501. A single replacement fraction is a poor basis for a permanent stop.

The [monthly reader](disruption.py) covers 58 [Comtrade](https://comtradeplus.un.org/) responses from January 2022 through October 2026. Require US reporter, H6, import, total transport, C00, second partner zero and one unestimated nonnegative whole item count (unit 5) per required key. The 2022 rows fail coverage. The [market comparison](commerce.py) uses 20 additional partner pages for 2025 and 2026 and annual files for 2023–25. Equipment counts agree with annual totals in all three years. Annual compressor totals differ from monthly sums by +9, −9 and 0. All monthly, partner and annual request URLs and hashes are in [files.json](files.json). See [the monthly results](disruption.json) and [partner totals](commerce.json).

## What an interruption can remove

Use actual monthly 2026 quantities as the target, kill direct Chinese arrivals immediately and assume no advance purchases. The scenario starts in January. A further loss represents any combination of interdiction, withdrawal, freight problems and unfilled commitments. We specify unavailable deliveries in aggregate. No evidence here assigns a probability to the loss, identifies a route or measures military effectiveness.

| Ten-month case, opening stock zero | Equipment on time | Compressors on time |
| --- | ---: | ---: |
| Direct stop | 86.44% | 88.24% |
| Also lose 25% of other suppliers' items | 64.83% | 66.18% |
| Also lose 50% of other suppliers' items | 43.22% | 44.12% |
| Lose 25% of other suppliers and separately 25% of Thai items | 48.94–64.83% | 65.02–66.18% |
| Direct stop, survivors add 25% from March | 98.09% | 97.38% |
| Direct stop, double orders | 43.22% | 44.12% |

The Thai loss is an illustrative upstream dependency. With B surviving items and losses P and Q, the joint loss is between max(P,Q) and min(B,P+Q). The Thai portion lies inside B. A share of an already lost shipment cannot disappear again. The scenario rounds losses down monthly. [Studies.ImportCalendar.overlap](../../proofs/Studies/ImportCalendar.lean) proves that all integer overlaps in the range have witnesses.

Replacing everything while doubling the import order requires 2.314 times surviving equipment receipts in aggregate, or 3.085 times after the additional quarter loss. The 2025 direct-stop figure was 2.863. These are necessary volume ratios. Each delivery must still clear the deadline and [fit the application](factories.md). For factory constraints see [doubling](doubling.md) and [materials](materials.md).

## When the extra units arrive

Suppose survivors can ship 25% more in every month starting March, with no initial stock. Ten-month arrivals reach **8,779,878** against demand of **8,456,127**. January still misses 53,893 and February 107,357. Later surplus can fill a backlog. It cannot restore the missed deadlines.

For orders D and receipts R the opening stock needed to meet every deadline is the largest positive cumulative gap, max over t of zero and Σ through t of (D − R). With starting stock S, count max(0, gap − S) missed on time once. Hold unused arrivals for later. Every order has a single monthly deadline. No spoilage, storage cap or lead-time uncertainty. The [replacement proof](../../proofs/ResearchLab/Economics/Replacement.lean) supplies the prefix and contract tests.

- [Studies.ImportCalendar](../../proofs/Studies/ImportCalendar.lean) proves `early_misses` and `march_cannot_fix`. Less than 161,250 interchangeable opening items cannot be repaired by **any** March contract. Under immediate constant monthly supplements, `constant_iff` requires at least 164,324 items a month. The binding prefix ends in May.
- [Studies.FiveClasses](../../proofs/Studies/ThaiClock.lean) proves `shared` and `separate`. Requiring prior stock in the correct tariff class raises the delayed case from 161,250 to **488,535**. The line for certain reversible heat pumps alone needs 348,625. Even these groups contain incompatible products. The [pooling bound](../../proofs/ResearchLab/Economics/Pooling.lean) explains why combining inventories can hide a shortage.
- [CheckTradeStop](../../proofs/CheckTradeStop.lean) reads each monthly input from the published tables. [Results](cooling.json) include horizon shifts for a full 2025 calendar, a later three-step ramp and stocks sized as whole multiples of one month's average missing Chinese volume. These are assumptions about usable stock.

Try two cases with the saved monthly counts. Replace `841510` with `841430` for the compressor series. Both start with direct trade stopped.

```bash
python research/trade-stop/cooling.py --product 841510 --year 2026 --lag 2 --extra 25
python research/trade-stop/cooling.py --loss 25 --thai 25 --nested --demand 2
```

A next test needs a dated inventory by specification, domestic shipments and the distributor's actual delivery promises. Compare predicted unfilled orders with backorders on those dates. A working system at a home requires [more steps](households.md).
