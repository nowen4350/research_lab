# When Chinese shipments fell, what did other origins replace?

**Other origins often shipped more. Usually the gain was small relative to the loss.** In May–July 2025, among highly exposed US import lines with a large decline from mainland China, the median offset was **4.1% for items and 10.9% for kilograms**. More than half of the losses went unreplaced on 74% and 69% of lines respectively. Among *all* matched highly exposed lines, 40% and 36% had both the decline and the shortfall.

**What stood out was how widely shipments fell.** Large China declines affected 53.5% and 52.3% of highly exposed lines, more than in any of [ten earlier windows](history.md), even on shared products. Once a large decline occurred, failure to replace half was less frequent than in eight earlier windows in each unit. A high joint rate also occurred in 2023. The ranking of those two years depends on product coverage.

This tests one assumption in the [trade interruption study](../trade-stop/). The US still traded with China. Observed deliveries reflect both supply and buyers' choices. We cannot infer how much demand went unmet, which country controlled a supplier, or what would happen to GDP in a complete stop.

[Magnet weights and Japanese dispatches](magnet-balance.md) · [Finished goods](diversion.md) · [Monitor components and reporting incentives](monitor.md) · [Results](results.json) · [Historical comparison](history.md) · [Alternative origins](alternatives.md) · [Peaks and additional losses](origins.md) · [Dollars versus quantities](values.md) · [Replay](#replay)

## Five predictions

The [plan](protocol.md), [rules](offset_rules.py) and [two prediction digests](forecasts.json) were committed in [24f7e48](https://github.com/nowen4350/research_lab/commit/24f7e48a707df83122dc0fb49711cca73c4ebb97) before downloading the 2025 Census files. This was a retrospective test. The tariff news, two cooling products and other related research were known. Each prediction had to clear its chosen threshold in both unit groups. Each tariff line counts once except in the final comparison. These are overlapping tests.

| Test | Items (NO) | Kilograms (KG) | Decision |
| --- | ---: | ---: | --- |
| More than half of large declines have less than half offset | 801/1,077 (74.4%) | 636/919 (69.2%) | Pass |
| Summing origin peaks improves absolute error by ≥1 point against **both** alternatives | +0.549 vs pooled, +2.362 vs unchanged | +1.132 vs pooled, −0.003 vs unchanged | Fail |
| A majority of these shortfalls retain at least half their absolute deficit in the annual comparison | 673/801 (84.0%) | 485/636 (76.3%) | Pass |
| Value rises for ≥10% of highly exposed lines whose total quantity falls ≥10% | 190/1,122 (16.9%) | 106/847 (12.5%) | Pass |
| High exposure has lower median capped retention than low exposure in ≥55% of shared headings | 76/148 (51.4%) | 130/278 (46.8%) | Fail |

A **large decline** means Chinese quantity fell at least 30% from May–July 2024. High exposure means China supplied at least 25% of 2024 quantity. Low means at most 5%. Heading comparisons use the same unit and first four digits. Six and 46 heading ties count against the prediction. In the same lines a year earlier, the high group came in lower in only 39 and 92 headings. That earlier comparison selects exposure at the end of the period. See [rolling comparisons with fresh screens](history.md).

**Selection matters.** The first test conditions on a fall in one part of a total. The fifth asks an unconditional question about high versus low exposure. They have different denominators and can give different answers. A joint event forces a total decline above 3.75% because half of 30% of a quarter is 3.75%. The 10% decline in the dollar test selects a different group.

## What we measured

Use [US Census general imports](https://www.census.gov/foreign-trade/data/IMDB.html), first reported quantity on a ten-digit tariff line. Sum subcodes and districts within country of origin. Take July cumulative less April cumulative in each year. Mainland China is 5700. Hong Kong, Macao and Taiwan remain separate. An absent origin in a complete line contributes zero. An absent line stays unknown. Keep a line only with matching short description and unit across snapshots and nonnegative quantities and values by origin. No pooling of physical amounts between codes.

In 2023 and 2024 require at least 1,000 items or kg per window. Exclude chapter 93, chapters outside 01–97 and four previously studied headings (2825, 8414, 8415, 8505). The screen removed 256 codes on scope, 1,427 on definition or coverage changes, 4,858 on unit and 1,560 on size. The [receipt](forecasts.json) contains 10,388 general-import forecasts. We found 10,296 comparable targets in 2025 with **no** minimum target volume. Of 2,025 NO and 1,769 KG high lines, 13 and 11 were unmatched. All 1,437 shortfalls had comparable annual records.

For one line let C and O be the earlier quantities from China and elsewhere, D and Z their later quantities. The China loss is L = C − D. The outside gain is G = Z − O. The total shortfall is L − G. We report G/L only with a positive L. More imports can arrive even with unchanged production. A country could have redirected orders, drawn stocks or used Chinese parts.

| Among large declines | NO | KG |
| --- | ---: | ---: |
| Any positive gain elsewhere | 627/1,077 | 562/919 |
| At least half offset | 276/1,077 | 283/919 |
| Full offset | 145/1,077 | 174/919 |
| 10th, 50th, 90th percentiles of offset | −76.0%, 4.1%, 129.9% | −83.3%, 10.9%, 227.6% |
| Median total volume relative to 2024 | 66.7% | 69.6% |

The [concentration comparison](alternatives.md) finds less protection in a long list of origins than the unadjusted differences suggest. Matching on heading, China share and volume retains just 449 NO and 244 KG lines. The remaining difference changes sign when individual headings are removed.

## What can change the answer?

**Expected orders.** Scale both initial quantities by a common r and keep the large-decline screen fixed. Half replacement then requires r ≤ (2Z + D)/(2O + C) while the loss remains positive. This is a sensitivity analysis on both initial flows, independent of the names of the products. For the selected lines a China loss remains positive over the whole range.

| Baseline relative to earlier quantities | 80% | 90% | 100% | 110% | 120% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Less than half replaced, NO | 56.0% | 66.7% | 74.4% | 82.4% | 86.8% |
| Less than half replaced, KG | 51.1% | 59.2% | 69.2% | 75.7% | 80.8% |

At 80%, the votes are 603/1,077 and 470/919. Even assigning every unmatched high line to the group with a large decline **and** successful replacement leaves strict majorities. The KG margin at this endpoint is only five votes above a tie. This does not withstand arbitrary product-specific demand changes.

**Timing.** If the May–July total deficit is H and gains in January–April and August–December are E and F, the annual deficit is H − E − F. The persistence test is equivalent to 2(E + F) ≤ H. Of the shortfalls, 331 NO and 292 KG had higher receipts before May. Annual totals caught up in 87 NO and 108 KG. Of those, 36 and 48 needed the earlier gain to catch up. Even exact annual balance leaves the buyer's stock and the time of delivery unknown. The late term includes any revisions across archives.

**Definition.** [Entries for consumption](https://www.census.gov/foreign-trade/reference/definitions/index.html) can cross the customs boundary at a different time than physical arrivals. Rescreening on that basis gives 821/1,093 and 644/943 below half. Holding general-import labels and products fixed and rebuilding quantities on the other basis leaves 10,290 pairs. On these, the shares move from 74.4% to 75.3% and 69.2% to 69.2%. Eighteen of 1,045 and 12 of 899 common large declines switch sides when separately screened. The five decisions remain unchanged under independent selection.

**Direct months.** Summing the three monthly columns directly gives 10,342 matches and the same five decisions. All 10,296 shared lines agree on base and later totals, later Chinese quantity and the shortfall indicator. The methods can select different products because the label dates and minimum quantities apply to different files.

**Grouping.** Resampling four-digit headings as blocks 2,000 times with replacement gives central 95% ranges of 71.1–77.4% and 65.8–72.3% for the conditional shortfall rate. The 283 and 434 blocks contain highly exposed lines. The resampling keeps lines and forecasts together within a heading, seed 5301. Treat these as sensitivity to product composition. The dataset is a finite administrative file. Shared regulations, suppliers and demand can move many headings at once.

## Cross-check against cooling

The two previously studied products were excluded from scoring. The [UN series](../trade-stop/cooling.md) and Census refer to related US declarations, so agreement cannot count as an independent sample. Differences are Census less the earlier series. Both Census methods give the same totals here.

| Product | Total difference in 2024 / 2025 | China difference in 2024 / 2025 | Offset, Census / UN |
| --- | ---: | ---: | ---: |
| Equipment 841510 | +13,896 / +1,768 | +8,030 / +51 | 42.03% / 43.48% |
| Compressors 841430 | −4,468 / −2,249 | −11,157 / −2,241 | 97.34% / 97.00% |

The difference in levels remains unresolved. A revision or a difference in reporting rules would require a dated concordance to establish. Both sources put equipment below half and compressors above it.

## What Lean checks

- [From assembly records to Lean](monitor-proof.md) uses [Studies.Monitor](../../proofs/Studies/Monitor.lean). With one unit per step, explicit stock limits and alternative capacity by the same deadline, `cells_needed` gives the necessary fresh input count. `cutoff_iff` tests flexible stock. Run `just verify-monitor-path` for the selected edges, integer quantities and proof signatures.
- [Offset](../../proofs/ResearchLab/Economics/Offset.lean) proves the balance, the exact scaling threshold with positive denominator, the interval endpoint test, persistence and the missing-vote conditions. [FailureRate](../../proofs/ResearchLab/Economics/FailureRate.lean) proves the physical floor and gives an example below the 10% screen.
- [Studies.Reallocation](../../proofs/Studies/Reallocation.lean) applies these comparisons in `missed_half`, `persistent`, `low_path`, `all_exposed` and `two_sources`. [CheckReallocation](../../proofs/CheckReallocation.lean) checks the counts and scaled errors against JSON. [Origins](origins.md) and [values](values.md) give the remaining applications. The proofs take the extracted quantities and the reporting conventions as premises.

## Replay

```sh
just verify-reallocation
just verify-proofs
just verify-reallocation-data .local
just verify-reallocation-sql .local
```

The [pinned release](../../releases/reallocation-v1.json) links the tested revision to its inputs and [five clean replay commands](../../releases/#factories-and-suppliers). The first command above checks the frozen code hashes, reported counts and tests from Git. The second uses the [pinned Lean environment](../../proofs/). The third needs the **46 private inputs** in `.local/reallocation/v1/` listed in [files.json](files.json). Verify all hashes and reference passages, read the fixed-width text inside the Census archives, reconcile all four fields against commodity totals and both customs-value fields against the separate country tables, rebuild both prediction digests, rerun the comparisons and match [the history](historical.json). The country check catches swaps that can leave a commodity total unchanged. Census does not add unlike product quantities into a country-wide physical total here. Both checks use the same underlying customs reports. Three reader processes work from the archives without a local result cache. No network access is required.

The last command is an independent implementation of the five original comparisons. [A fixed-column reader](audit_imports.py) and [one DuckDB query](offset_panel.sql) reconstruct quantities directly from eight of those ZIP files. They take the whole-product totals from the commodity table and the focal country's receipts and outside peaks from the detail table. They import no prediction or scoring code. The check compares counts, heading ties and all ten errors against the published record. The same source declarations underlie both calculations.

The [search record](search.json) covers sixteen local abstract queries. The OECD concentration note was available in the web reader. The direct archive request returned HTTP 403. Its data are outside the calculations. One paper about carbon tariffs was outside the test. PubMed and the local arXiv selection have limited trade coverage. The [St. Louis Fed](https://www.stlouisfed.org/on-the-economy/2026/feb/us-import-price-dynamics-2025-tariffs) and [Board of Governors](https://www.federalreserve.gov/econres/notes/feds-notes/vietnams-export-boom-to-the-u-s-the-role-of-Chinese-firms-20260717.html) inform interpretation. They supply no estimates to the five tests.
