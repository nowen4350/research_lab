# A year of steel in three months

**Three months of Chinese entries exceeded one buyer's annual request.** In the three customs districts covering the ports in [two of Silgan's applications](steel_balance_silgan.md), reported Chinese imports for consumption of this kind of tinplate totaled **29.24 million kg** in March 2025–February 2026. May through November had no reported Chinese flow. The same seven months saw **more** tinplate enter the US and **less** enter these districts than a year earlier. The five ports' gross vessel weights instead rose.

At a hypothetical steady requirement of 25 million kg a year, bridging seven months entirely with stored material takes **14.58 million kg**, even if the buyer could take every suitable Chinese coil. Open the comparison to Taiwan, or to German, Dutch and British material, and there is enough in time with suitable storage. Require the closest recorded alternative, France and Spain, and the entire year's local entries were only 9,320 kg. We can reject some routes to adequate supply. We cannot infer how many cans went unmade.

## Which places and dates?

This is a follow-up selected after seeing the [national comparison](steel_balance_silgan.md#what-could-enter-by-the-deadline). The Chinese request and the matching French/Spanish request both specify **12 shipments** and the same five ports. The [BIS guide](https://web.archive.org/web/20250206081130id_/https://www.commerce.gov/sites/default/files/2019-06/232%20Portal%20External%20User%20Guide%20Version%2006_10_2019_0.pdf#page=20) describes the shipment count and ports. The [earlier form](https://www.reginfo.gov/public/do/DownloadDocument?objectID=89306001#page=2) asks about estimated shipments and ports of entry. The [Census crosswalk](https://www.census.gov/foreign-trade/schedules/d/distcode.html) gives New Orleans (2002), Los Angeles (2704), Long Beach (2709), Stockton (2810) and Oakland (2811). Keep the whole of districts 20, 27 and 28. Compare rival suppliers over those same districts, even if other applications list other ports. State of use and final buyer are unknown.

* **Immediate option.** Allow every day of both endpoint months in the 120-day comparison, October 2024 through February 2025. Nationwide, 19,926,155 kg entered from France and Spain. Just 180,438 kg entered in these districts. That is also the **highest** such total in 35 rolling twelve-month periods, under 1% of the 25 million. China had 32,057,340 kg across the five months. Remove New Orleans and the highest Chinese year in the remaining two districts was only 19,158,351 kg. No port plan is assumed binding.
* **A year of use.** Start in the first full month after the combined 120-day lead from the October 16 creation date. Treat 12 shipments as motivation for testing 12 equal monthly uses. The filing specifies neither equal lots nor monthly use. Compare every other available annual start from the first full month after filing through November 2025. Inspect the longest block of zero reported Chinese entries inside the main year. The block is chosen **on the outcome**, so its severity has no out-of-sample interpretation.
* **A prior counterexample.** November 2023 through May 2024 also had seven consecutive months without Chinese entries in these districts. Taiwan had seven months without entries in May–November 2023. The 2025 gap does not identify a new policy effect.

## A reversal with geography

Year-over-year changes during May–November 2025. Use the [December 29, 2026 UTC Census retrieval](steel_balance_inputs.json). District quantities refer to HTSUS 7210120000. The last row uses a different measure.

| Geography and measure in kg | China | All other origins | Total |
| --- | ---: | ---: | ---: |
| Nationwide, consumption | −22,892,717 | +96,425,925 | **+73,533,208** |
| Districts 20, 27, 28, consumption | −22,742,166 | +17,345,480 | **−5,396,686** |
| Just 27 and 28, consumption | −6,054,861 | +15,828,019 | +9,773,158 |
| Districts 20, 27, 28, general | −22,742,166 | +21,026,728 | −1,715,438 |
| Five named ports, gross vessel weight | −22,965,438 | +29,691,628 | **+6,726,190** |

The six non-Chinese origins on the applications matching dimensions and coating gained **25,534,296 kg** in the three districts. This alone exceeds China's loss. The remaining origins together lost 8,188,816. A test that stopped after finding alternative suppliers would have gotten the sign wrong.

Taiwan explains the difference between general and consumption changes arithmetically. Its general quantity exceeded the latter by 3,681,248 kg in these months, with no such difference a year earlier. This alone cannot identify inventory. At [port level](https://www.census.gov/foreign-trade/reference/guides/methodology/usatradeonline-port-tech.html), Census reports where cargo was unloaded. Clearance can occur elsewhere. HS 721012 vessel weight includes normal packaging and excludes nonvessel traffic. The tiny French/Spanish flow and the Chinese gap survive this different check. The all-origin decline **does not**. Do not add vessel weight to district kg, include containerized weight twice or treat district data as local use.

## How much would have to be stored?

Let `d` be monthly need, `e` an upper bound on usable new entries and `s` usable inventory. Allow any share of entries, instant use, no loss and no minimum final stock. Unused entries can go to other buyers. Necessary and sufficient limits are

```
minimum opening stock = largest positive sum of (d − e) from month one
minimum carry capacity = largest positive sum of (d − e) over any contiguous interval
```

Every interval needs its deficit available at the start. Conversely, start with the first amount and fill up to the second after use each month. Before first reaching capacity the first bound suffices. After reaching capacity each next interval is covered by the second bound. This limits stock **between** months. The [test](test_steel_balance_routes.py) enumerates all reachable inventories in 20,412 small cases.

| Three districts, March 2025–February 2026 | New entries, kg | Positive months | Minimum opening, kg | Minimum carry capacity, kg |
| --- | ---: | ---: | ---: | ---: |
| China | 29,240,060 | 3 | 14,581,885 | 14,583,334 |
| France and Spain | 9,320 | 1 | 24,990,680 | 24,990,680 |
| Germany, Netherlands and UK | 50,152,041 | 11 | 0 | 6,998,651 |
| Taiwan | 79,942,627 | 11 | 0 | 2,083,334 |
| All six non-Chinese alternatives | 130,103,988 | 11 | 0 | 2,083,334 |
| World | 208,838,282 | 12 | 0 | 0 |

Each row is a separate exercise at 25 million kg annually with equal monthly use. Round requirements **up** to whole kg. The buyer is never assigned any actual deliveries. The origin totals include other sizes and uses in this heading. Passing is weak evidence. The German, Dutch, British and Taiwanese specifications differ in recorded strength from the Chinese one. Diversion, yield losses, commitments elsewhere or rejection could only tighten a given source's limits. Other grades and routes can expand the set.

* **Timing.** A one-month delay with no prior arrivals in transit raises minimum opening Chinese stock to 16,665,219 kg. Conversely, the four complete calendar months November–February before this year alone had 32,057,340 kg from China. If about 45.49% were spare, compatible and stored, they could cover the opening amount. Countrywide, the same calculation of minimum opening stock with immediate use falls to 1,766,814 kg. For the 13 overlapping possible years the three districts have enough Chinese volume in total in all 13 but only two could start empty and meet every month from that origin. The count for Taiwan is 12 of 13. No independence is assumed.
* **Contraction or rescheduling.** Reduce uniform need by 10% and the seven-month requirement falls to 13,125,000 kg. Keep total annual need fixed but allow monthly use 50% above or below average. At most 7.5 months of average use fit in the five outside months. That leaves at least 9,375,000 kg to cover during the gap. With unrestricted timing all use could move outside it, reaching at least 2.4 times average use in some month.
* **Drop the filing amount entirely.** Over the full year, Chinese entries fell 21,188,261 kg in these districts. Other origins grew 44,752,307. New volume grew 23,564,046, despite offsets in only two of seven months with Chinese declines. If prior-year monthly entries from all sources were the target, the new year's entries could cover it with zero opening stock but **18,828,452 kg** of carry capacity for January–February. Delete all current-year Chinese entries. Now at least 5,676,014 kg of opening stock and 37,512,736 of capacity are required. Lower the target by 10% each month and just 22,638,866 of capacity suffices with no opening stock. These are thresholds. Prior imports include stockbuilding and might bear little relation to need.

No national mill shipment is assigned to a district. This is the imported portion of an order. The [domestic mill's timing statement](steel_balance_silgan.md#whose-commitment-counted) concerns additional volume, leaving existing deliveries open. For the posited 25 million, actual unmet kg remain between zero and the full amount. Dated usable inventories at the customer and distributor, matched to qualified receipts, orders and production, could shrink that interval.

## Recheck the quantities

[USA Trade Online](https://usatradeonline.census.gov/home) supplied two monthly and two annual reports. Choose world plus every country in the 249-code list. Use 44 district selections, all rate provisions and subcodes, and the five ports separately. January 2023–October 2026 includes a partial final year. [Rebuild](steel_balance.md#evidence-and-replay) checks 4,004 monthly and 846 annual district fields and 1,422 monthly and 318 annual port fields. Every reported world total balances against suppliers. All 1,180 national monthly quantity fields match the district sums. Test vessel, air and containerized vessel weights separately.

[Census permits suppression and geographic combinations](https://www.census.gov/foreign-trade/guide/sec2.html), and [individual businesses are not disclosed](https://www.census.gov/foreign-trade/reference/products/UTOAvailableData.pdf). A missing route contributes zero to the **reported** sum. Even an exact reconciliation cannot rule out shared omissions, reclassification, timing differences or use of other ports. Treat the limits as conditional on reported coverage. See [geography](steel_balance_routes.py), [inventory arithmetic](steel_balance_buffer.py) and `silgan_kg/routes` in [aggregate results](steel_balance_results.json).

[The Milwaukee check](steel_balance_milwaukee.md) tests the assumption of taking a listed entry port literally against a different buyer’s dated orders.
