# How did the world absorb the 2026 Hormuz disruption?

**Most lost Gulf production never reappeared as extra supply elsewhere.** From March through November 2026 seven Gulf producers supplied 9.3 million barrels a day (mb/d) less than in the preceding three months. A world balance attributes 1.4 mb/d of offset to the rest of the world. We can match 0.6 mb/d of that to individual producer forecasts. Of the remaining 7.9 mb/d world gap, 4.1 was lower use, 2.2 was planned stockbuilding forgone and 1.7 was an implied draw. The claim that lower use accounted for a majority fails an outside stock check.

[Bridge](#the-bridge) · [Stocks](#where-did-the-stock-barrels-come-from) · [Checks](#does-an-outside-count-agree) · [Uncertainty](#what-remains-uncertain) · [US–China lesson](#a-lesson-to-test-for-a-us-china-stop) · [Replay](#replay)

Supply, use and stock totals come from the [EIA's December 8, 2026 outlook](https://www.eia.gov/pressroom/releases/press595.php), which lists November as its last historical month. Recent months are estimates and will be revised. December is a forecast and is excluded. Growth expected before the war comes from the [EIA outlook completed on February 5](https://www.eia.gov/outlooks/steo/archives/feb26_base.xlsx).

## The bridge

All figures are average mb/d. The Gulf group is Iran, Iraq, Kuwait, Saudi Arabia, Bahrain, Qatar and the United Arab Emirates. Its baseline is output from December 2025 through February 2026, 30.8 mb/d. Use total liquids throughout the world balance. The March–November horizon contains 275 days. Weight each month by its length.

The comparison path adds February's forecast of **each month's change from 2025** to the revised 2025 level for that month. Apply that operation separately to world supply and use, holding the Gulf baseline flat. A revision of history alone then cannot create a surprise. The offset elsewhere is the difference between the Gulf loss and world shortfall under this convention. Neither the war's causal effect nor a producer's intention can be identified from that difference.

| Period | Gulf output lost | Added elsewhere | Supply gap | Lower use | Planned build forgone | Drawn from stocks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| March | 12.3 | 1.5 | 10.7 | 2.7 | 2.7 | 5.4 |
| April to June | 13.0 | 1.6 | 11.4 | 5.9 | 1.9 | 3.6 |
| July to September | 7.7 | 1.5 | 6.2 | 3.9 | 1.5 | 0.8 |
| October to November | 4.6 | 0.8 | 3.9 | 2.4 | 3.3 | −1.8 |
| **All nine months** | **9.3** | **1.4** | **7.9** | **4.1** | **2.2** | **1.7** |
| **Million barrels** | **2,553** | **375** | **2,178** | **1,123** | **593** | **462** |

Lost output minus additions elsewhere equals the gap. The last three columns add to the gap. A negative draw means stocks were being rebuilt.

- **Lost and restored.** Gulf output fell from 30.8 to 16.2 mb/d in May. By October 74% of that fall had been recovered. Renewed outages cut the recovery to 62% in November.
- **Spare capacity.** In January the EIA recorded 2.915 of OPEC's 2.955 mb/d of spare crude capacity in the Middle East. Spare barrels in the affected region cannot automatically be counted as replacement barrels.
- **Forgone build.** The market entered the war with supply expected to exceed use. That cushion is a forecast quantity. No one drew those barrels from a tank.
- **Rerouted.** Oil moving through the strait fell 16.5 mb/d between the fourth quarter of 2025 and the second quarter of 2026. Gulf output fell 12.7 mb/d. The 3.8 mb/d difference combines bypass shipments, storage inside the Gulf and changes in local use. It stays outside the bridge, since a diverted barrel was already counted when produced.

### How much replacement can we name?

The 22 individual producer series outside the seven with forecasts throughout the period in both vintages (STEO 3B and 3C) ran a net **0.602 mb/d** above their own rebased paths. Gains totaled 1.386, including 0.607 in the United States and 0.489 in Brazil. Declines totaled 0.785, including 0.430 in Russia. The last decimal differs from subtraction of rounded numbers. A sum of winners would almost reproduce the entire implied offset and miss the losers.

That leaves **0.761 of the 1.363 mb/d offset unallocated**. Other producers, aggregates and a different planned Gulf path can all contribute. Five of the seven Gulf countries lack full individual forecasts for these months in the February file. Keep this remainder visible. In [iran.json](iran.json), compare `named_outside` with `methods.rebased`. STEO identifiers use EIA country codes, including `papr_rs` for Russia.

## Where did the stock barrels come from?

EIA publishes monthly US stocks and commercial stocks in other OECD countries. Those account for 170 of the 462 million barrels drawn, or 37%. The other 292 million sit in a line EIA labels “other inventory draws and balance”, which also collects every error in supply and use.

Quarter-end estimates of government stocks let us open that line for April through September.

| April to September | Million barrels drawn |
| --- | ---: |
| US strategic reserve | 131 |
| US commercial stocks | 43 |
| Other OECD commercial stocks | −32 |
| Japanese government stocks | 82 |
| Chinese stocks, EIA estimate | 81 |
| Other listed government stocks, net | 7 |
| **Still unnamed** | **88** |
| **Total** | **401** |

Named stocks explain 78% of the net draw. Without the Chinese estimate that falls to 58%. The unnamed 88 million barrels equal 0.48 mb/d. Oil at sea, product stocks outside the OECD and measurement error could all contribute.

March needs a different explanation. EIA's balancing line was 4.6 mb/d. The IEA's preliminary count showed oil at sea falling by 3.8 mb/d as cargoes already under way were delivered and fewer replaced them.

## Does an outside count agree?

The IEA reports observed changes on land and at sea. EIA's world draw is use minus supply. The totals can disagree, although EIA also uses IEA data for some countries.

| Cumulative draw since February | EIA implied | IEA observed | Difference |
| --- | ---: | ---: | ---: |
| End of April | 285 | 246 | +39 |
| End of August | 544 | 507 | +37 |
| End of September | 570 | 509 | +61 |
| End of October | 483 | 462 | +21 |
| End of November | 462 | 500 | −38 |

Units are million barrels. The April figure is an early IEA estimate, and the November figure adds the reported monthly draw to October's total. The gaps run from 4% to 16% of the IEA count. The first analysis dropped a provisional 50 million barrel tolerance after September missed it. The replay restores the result as a diagnostic, with four passes and **one failure at 60.669 million barrels**. It was never a preregistered test. The agencies agree on the scale and **disagree on direction in November**. EIA has stocks rising 0.7 mb/d. The IEA has them falling 1.3 mb/d. Its November split is −95 million barrels at sea and +57 on land.

**Does lower use explain a majority?** Hold the 2,178.302 million barrel shortfall and the planned 593.312 million build fixed. Lower use must then equal 1,584.990 minus the assumed draw. It exceeds half the shortfall only below a draw of **495.839 million barrels**. EIA's implied 461.617 puts the share at 51.57%. Adding the IEA's 38 for November to its 462 through October puts it at 49.81%. This swaps one input to test sensitivity. The two IEA reports were issued a month apart and can reflect different revisions.

[Adjustment](../../proofs/ResearchLab/Economics/Adjustment.lean) proves the balance, the one-for-one change when a draw changes and why the decomposition cannot identify a draw from supply alone. In [Studies.EnergyChanges](../../proofs/Studies/EnergyChanges.lean), `closed`, `majority_limit`, `count_matters` and `not_robust` use integer thousands of barrels. [CheckTradeStop](../../proofs/CheckTradeStop.lean) checks their inputs. These proofs condition on reported quantities and the chosen baseline.

Two smaller checks use government submissions to JODI. From March through October, Saudi and Kuwaiti crude output fell 3.90 mb/d in JODI and 3.66 mb/d in EIA. Japan's total crude stocks fell 77 million barrels from March to September in JODI, close to EIA's 82 million for government oil.

## What remains uncertain

- **The expected path matters.** Repeating 2025 instead of using the February forecast puts lower use at 2.9 mb/d and additions elsewhere at 2.6. Holding December to February levels flat gives 2.3 and 1.9. Across the three paths, lower use closes 31–52% of the gap. The implied draw stays at 1.7 mb/d because it needs no forecast.
- **Demand is estimated.** The IEA says use fell 4.4 mb/d from a year earlier across the second and third quarters. EIA's tables give 3.8. That 0.6 mb/d disagreement exceeds the 0.48 mb/d of unnamed stocks, so the remainder cannot be assigned to hidden stocks. A summary of OPEC's December report has 2026 use rising 0.1 mb/d. EIA has it falling 2.3.
- **China is the weakest link.** JODI shows Chinese refinery runs exactly equal to production plus net imports. That series therefore carries no information about crude stocks. Its fall in apparent product use, 3.6 mb/d from April through September, compares with 0.9 in EIA. The IEA counted a 59 million barrel Chinese crude draw in September alone. EIA estimates 32 million for the whole third quarter.
- **Lower use mixes choice and shortage.** The IEA attributes almost half of the second-quarter fall to petrochemical feedstocks, where Gulf supply was physically missing. High prices, rationing, cancelled flights and weaker incomes overlap in the rest. These data cannot separate voluntary saving from forced loss.
- **Early forecasts were poor.** EIA's projected March to November stock change ran from a 445 million barrel build in March to a 1,574 million draw in June. The latest estimate is a 462 million draw.
- **One official label looks wrong.** The “World total oil supply” row on EIA's November security page matches its own outlook only when shifted one quarter later. This note uses the outlook. The strait figures on that page are EIA estimates from ship tracking, which became less reliable during the war.

The bridge closes by definition, so closure is an arithmetic check. Evidence comes from comparisons that could have failed.

## A lesson to test for a US-China stop

In the first full quarter, production elsewhere offset 12% of the lost Gulf output. Over nine months the range is 15–28%, depending on the expected path. Stocks and lower use did the rest, and goods already at sea softened the first month.

A proposed test for manufactured goods would measure extra production outside China during the first two quarters as a share of lost supply. Count qualified output of the same good. Separate diversion and re-exports. Deduct additional Chinese content only where a bill of materials and actual shipments support a common unit. A median above 30% would reject a proposed analogy. That threshold is a judgment just above the oil range. [The Thai example](factories.md) shows why a change in US imports alone cannot run this test.

First measure spare qualified capacity outside the affected route, usable stocks in days and goods in transit. Oil is standardized and entered this crisis with large public reserves. Many manufactured parts have neither advantage, while some may have more idle capacity abroad. The oil shares should not be used as parameters.

[European gas](gas.md) illustrates the importance of planned storage. Liquefied gas through the strait fell from 10.5 to 0.8 billion cubic feet a day and had recovered only to 1.4 by the third quarter. Oil flows had recovered from 5.1 to 9.1 mb/d.

## Replay

```bash
python -m pytest -q research/trade-stop/test_iran.py
IRAN_INPUT=.local/trade-stop/v1 python -m pytest -q research/trade-stop/test_iran.py
```

The first command needs no private files. The rebuild checks every input hash, runs offline and takes about 15 seconds. [Results](iran.json) hold each month and method. [Inputs](iran-inputs.json) list URLs, table rows, sizes, hashes, digests of short source passages and paper searches.

The private replay uses the May IEA PDF and archived Oil & Gas Journal summaries where the IEA site refused the downloader. We separately checked the public IEA reports for [March and April](https://www.iea.org/reports/oil-market-report-may-2026), [August](https://www.iea.org/reports/oil-market-report-september-2026), [September](https://www.iea.org/reports/oil-market-report-october-2026), [October](https://www.iea.org/reports/oil-market-report-november-2026) and [November](https://www.iea.org/reports/oil-market-report-december-2026). The OPEC figure comes from a [consultancy summary](https://edgeconsultancykw.com/opec-momr-december-2026/). The IEA revises these counts, so its cumulative totals need not equal the sum of earlier monthly reports.

The next check will replace the November estimates with EIA's January 12, 2027 outlook and see whether the two agencies then agree on the direction of stocks.
