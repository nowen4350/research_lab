# How long could earlier shipments hide a supply interruption?

In spring 2025 a rolling line at a Turkish tinplate supplier stopped after a fire. A US importer reported a supply problem lasting about four months. **Turkish exports of thin tinplate to the US fell 92% in the second quarter. US general imports from Turkey rose 167%.** A US buyer had named the mill. Its parent company reported higher food-can volumes. Those three measurements can coexist.

At least 9,735,025 of the 10,382,746 kg entering the US from Turkey in that quarter had to come from outside that quarter's recorded exports to the US. With comparable flows and one to four months between records, **99.47% to 100%** of the arrivals came from earlier dispatches. The data nearly reconcile at those delays. They do not establish the path of any one coil.

This was a search for a counterexample after seeing the [USITC supply responses](steel_balance_after.md#which-customers-could-switch), the [customs match](steel_balance.md#selection-and-scope) and the manufacturers in Seneca's filings. The latter name Toyo, without establishing the plant. Crown's filings identify Tosyali Toyo explicitly. I selected the buyer, code, windows, mirror checks and alternatives with knowledge of outcomes. No forecast test.

## The two records of the interruption

[USITC publication 5745, PDF p. 169](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=169) mentions both Erdemir and Tosyali Toyo. [Table 7.6](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=172) reports the March 2025 interruption and expected three months of downtime. It spells the name Toysali and cites [GMK, March 7, reporting Argus](https://gmk.center/en/news/turkeys-tosyali-toyo-shuts-down-rolling-line-after-fire-argus/). These are one account. The same table also describes trials of a capacity expansion starting in November 2024. It gives no realized output for the fire quarter. [The importer response](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=71) mentions a Turkish mill fire without identifying the firm, line or grade. Count neither an actual restart date nor a lost output quantity from those statements.

Compare **kg of tin-coated iron or nonalloy flat steel at least 600 mm wide and under 0.5 mm thick**, HS 721012 / HTSUS 7210120000. The two countries' reports measure successive stages. Never add them.

| Q2 quantity, kg | 2024 | 2025 |
| --- | ---: | ---: |
| Turkey exported to world | 21,070,708 | 6,910,845 |
| Of which, reported to US | 7,968,034 | 647,721 |
| US general imports from Turkey | 3,883,996 | 10,382,746 |
| US entries for consumption from Turkey | 3,883,996 | 10,382,746 |
| US entries for consumption from China | 1,823,122 | 45,600,698 |
| US entries for consumption from Germany | 75,342,347 | 117,213,836 |
| US entries for consumption from all origins | 237,319,034 | 360,518,469 |

A large first quarter came before the low export quarter. Turkey's US-bound flow went from 20.94 million to 0.65 million to 33.34 million kg over Q1–Q3 2025. World shipments of the same product fell from 57.53 million to 6.91 million then rose to 42.43 million. **Negative controls.** Turkey's world exports of chromium-coated steel under 721050 rose from 1.40 million to 1.53 million kg year over year in Q2. Other zinc-coated steel under 721049 went from 293.95 million to 288.11 million. But US-bound 721049 also collapsed, from 17.23 million to 0.20 million. The US destination faced more than a single mill event.

[Proclamation 10896, p. 11](https://www.govinfo.gov/content/pkg/CFR-2026-title3-vol1/pdf/CFR-2026-title3-vol1-proc10896.pdf#page=11) treats generally approved exclusions ending March 12 differently from previously granted product exclusions with time and volume limits. [Proclamation 10947, p. 3](https://www.govinfo.gov/content/pkg/CFR-2026-title3-vol1/pdf/CFR-2026-title3-vol1-proc10947.pdf#page=3) raises the general additional rate to 50% on June 4. In [USITC 5745, table 2.1](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=68) 22 of 27 importer responses indicate an impact of Section 232 measures and 22 indicate an impact of new or modified tariffs. These response sets may overlap. Purchase timing, tariffs, order mix, inventory and other mills remain competing explanations. No duty treatment or payment is inferred for a buyer.

## Can timing alone explain both series?

The [UN compilation manual, annex 9.C](https://unstats.un.org/unsd/statcom/43rd-session/documents/BG-IMTS2010-CM-E.pdf#page=117) discusses time in transit, warehousing and the recording of documents. The export country records destination and the US records origin. Transshipment, re-exports, territorial coverage, revisions and classification can break a match. The following test deliberately assumes **all** kg can be aligned solely by recording delay. It is a feasibility test.

* Start with all Turkish exports to the US in 2024 and 2025. January–May 2025 exports and March–July US general imports differ by just 6 kg. Two individual positive export months match exactly two months later. None do at zero, one, three, four or five months. Yet matching at exactly two months leaves **22,251,474 of 90,023,957 kg** of July 2024–December 2025 US arrivals unexplained. Let delays vary from one through three months and all those arrivals can be covered, using each dispatch at most once. Some exports remain unused.
* Now require **each export to arrive** and every US arrival to have a dispatch. Include arrivals back to January 2024 and follow all 108,008,566 kg of departures through the last permitted arrival month. Let December 2023 and earlier dispatches still on the way be unknown, with dates free. Also leave subsequent 2026 dispatches free. At one to three months even the best matching leaves 3,357,733 kg of exports and 2,313 kg of arrivals unmatched. Allow one through four months and an exact match is feasible with 2,313–82,172 kg initially in transit. Raise the minimum to two months and the smallest feasible maximum becomes seven.
* **Try to break the four-month result.** Move both starts back to January 2023. Now 148 kg of exports and 2,314 kg of US arrivals cannot be matched at one to four months. Exact alignment in this larger sample requires letting the maximum reach ten months. Those tiny discrepancies are poor evidence for a physical ten-month voyage. Annual and monthly 2023 exports themselves differ by 2 kg on the US side and 39 kg worldwide. Use the monthly observations as printed. The [results](steel_balance_results.json) repeat the test with US consumption entries, allowing for storage before clearance.

**A sharp conditional bound.** For April–June 2025 the same-quarter gap without imposing any delay is at least 10,382,746 − 647,721 = 9,735,025 kg. At one to four months only May exports can contribute to Q2. April has no reported dispatch, June is too late. Allocate all 54,960 kg from May to June, then alternatively to July. Both choices leave the full two-year balance feasible. This bounds earlier arrivals in Q2 at **10,327,786–10,382,746 kg**. It does not say when orders were placed or which mill shipped them.

### How to reproduce the bounds

Use the [Comtrade public preview](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=792&period=2025&partnerCode=0%2C842&partner2Code=0&cmdCode=721011%2C721012%2C721210%2C721050%2C721049&flowCode=X&customsCode=C00&motCode=0&maxRecords=500) for reporter 792, world and 842 (USA, Puerto Rico and US Virgin Islands), exports, original H6 aggregates. All 26 annual/monthly 2024–25 packets fit within 500 rows each. Use net weight in kg without the estimation flag. Ten monthly 721012 records have zero auxiliary quantity with positive net mass. Two have estimated auxiliary quantity. All 17 available annual net weights match monthly sums. July, August and full-year 2024 world 721049 lack mass. Omit affected comparisons. Absent partner lines contribute zero **reported** exports, subject to the annual check. The earlier extension uses 13 packets of 721012 alone. For the other side use [Census USA Trade Online](https://usatradeonline.census.gov/home) quantity 1 general imports and the separate consumption measure, summed over the 44 districts and checked against annual reports.

For monthly dispatches `x` of length `n`, use receipts `y` through month `n+h`, delay in `[l,h]`. Write `X(t), Y(t)` for the first `t` months' sums, zero before the start. The opening amount `B` must satisfy both inequalities.

```
max [Y(t) − X(t−l)] ≤ B     for 0 ≤ t ≤ n+l
min [Y(t) − X(t−h)] ≥ B     for h ≤ t ≤ n+h
```

The first blocks future supply. The second forces delivery by the last possible date. They suffice by pairing in order. Every unassigned early receipt before the first deadline can use a suitably dated earlier dispatch. After the last known dispatch becomes eligible, any remaining receipt beyond those already shipped can use later supply.

The [independent count of mismatches](steel_balance_fire.py) pairs oldest eligible supply first. A later eligible unit can always replace the older one in a future match. First maximize covered receipts in months that cannot use outside supply, then maximize exports matched anywhere. The two optima can coexist because an augmenting path adds a match while retaining every previously covered receipt. Reverse time and exchange the roles to count the latter. [Tests](test_steel_balance_fire.py) enumerate all assignments on small integer examples, checking both the opening range and the minimum loss on each side.

## An apparent replacement changes sign

For the same 721012 line, compare each three-month window with one year earlier. All numbers are changes in million kg of US entries for consumption, rounded. The first start is the first full quarter after the March event. Delays vary, so include every shift from zero to five months.

| Start in 2025 | Turkey | China | Germany | All origins |
| --- | ---: | ---: | ---: | ---: |
| April | +6.50 | +43.78 | +41.87 | +123.20 |
| May | +2.78 | −13.44 | +48.74 | +80.70 |
| June | −1.60 | −34.64 | +42.09 | **+27.68** |
| July | −1.75 | −33.82 | +14.56 | **−14.82** |
| August | +14.18 | −3.13 | −17.31 | −34.92 |
| September | +17.13 | −8.97 | +2.48 | +19.65 |

The June start looks like Germany alone could offset both lost flows. Move a month later and total imports fell. Widen to the tin mill basket of [the 2026 inquiry](steel_balance_after.md#a-likely-unit-error-in-appendix-e) and Turkey **gained 1,300,481 kg** in June–August. Steel with a different coating can drive a different answer for the same exporting country. Neither comparison has monthly domestic shipments in this period.

**Control for the suspected units error.** [Table 4.10, PDF p. 114](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=114) has 36 months × six source columns. Keep 16 dashes out of the numeric test. Of 200 printed numbers, 156 match the pinned Census mass in rounded short tons including 21 of 22 Turkish entries. Zero match CIF plus calculated duty in thousands of dollars. The 44 mass discrepancies remain open to revisions or scope. This positive control argues for treating the appendix E warning as specific to that table. No dollar comparison enters a flow.

## Two supplier requests with the same technical specification

In the [BIS steel exclusion extract](https://web.archive.org/web/20260507035347id_/https://232apppublicextract.azurewebsites.net/data/BIS232Data.zip), use the exact company name Crown Cork & Seal USA, Inc., allowing trailing tabs. Among 461 filings, 52 for this code were created in 2024. Both Turkish filings name **Tosyali Toyo**. For each there is exactly one German application naming **Thyssenkrupp** with the same amount, reported average consumption, product description, dimensional and strength fields, delivery estimates, US availability comments, ports and status. The importer names differ. The Turkish forms were created July 19 and posted July 22, 2024. The German pair followed August 23 and 26. All four show granted. Another German request matches one gauge and description but differs in amount and consumption.

Crown described domestic food-can production and said US mills could not supply the width and technical requirements for the application it called DNI. The steel is 1,201–1,205 mm wide (about 47.3 inches) at two separate thickness ranges, 0.2629–0.2848 and 0.2923–0.3167 mm. The recorded yield range is 276–374 MPa. Crown described tooling, forming, welds and surface requirements. The lead-time fields give 30 days of manufacture, 50 of shipping and 95 for delivery. The estimates are separate. Do not sum all three or infer a purchase date.

* The [Tosyali Toyo catalog, p. 14](https://www.tosyalitoyo.com.tr/uploads/file/457ec0f19d40b0e69e12bf9df89b68fc-1734960697444.pdf#page=14) includes both gauges at up to 1,235 mm in a single-reduced coil range. The cut sheet limit in that row is 1,175. [Thyssenkrupp's dimensional table, p. 17](https://www.thyssenkrupp-steel.com/media/content_1/branchen/product_range_packaging_steel_thyssenkrupp.pdf#page=17) gives 1,220 mm for coils and 1,140 for sheets in the relevant standard ranges. The German limits are a manual reading bound to the archived PDF digest. [The producer discusses D&I food cans](https://www.thyssenkrupp-steel.com/en/newsroom/highlights/dwi-can.html). A catalog rectangle says little about actual metallurgical properties, special orders, qualification or capacity on a given date.
* [Compare all 52 applications](steel_balance_options.md). The US producer filed objections on 32 of 32 narrower requests and zero of 20 wide ones. At a fixed 95-day delivery estimate the split remains. Both Turkish requests cite the same earlier grant despite different gauges.
* Count the Turkish 40 and 65 million annual kg once. Do not add the German amounts. Test 105 million as one hypothetical annual need across gauges and 90 million as the alternative sum of the two reported average consumption fields. Even those fields could overlap in use. Requests reveal options. Neither need nor the quantity using an exclusion is observed.
* [The 2025 Commission survey](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=100) places producers' reported shipments outside D&I. Nonsubject imports supplied the majority of that category. [China and Turkey had most shipments below 39 inches](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=103). The corresponding Chinese and Turkish width-by-product cells are suppressed in [D.2 and D.4](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=208). Do not infer that no US plant could make the product.

### Could one source cover the whole amount?

Use 2025 entries for consumption in this code from **all mills for all customers**, counting at clearance. Carry qualified stock without loss, allow diversion of any surplus, use 8.75 million kg per month. The four US districts containing Milwaukee, Cleveland, Camden and Baltimore are 37, 41, 11 and 13. The fifth port named, Burns Harbor, does not appear separately in the Census list. [Ports of Indiana](https://www.portsofindiana.com/?p=8311) describes it as serving metropolitan Chicago. Try adding all of district 39. Neither proxy identifies Crown's routes.

| 2025 boundary | Turkey, million kg | Germany, million kg | China, million kg | German share for full year | Starting empty, with storage | Without storage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| US | 66.92 | 364.94 | 102.96 | 28.77% | 43.07% | 93.54% |
| Four districts | 22.71 | 258.61 | 46.89 | 40.60% | 55.42% | **115.34%** |
| Plus Chicago | 45.48 | 310.41 | 47.48 | 33.83% | 55.42% | 93.54% |

The last three columns give the minimum constant fraction of German flows usable and free for this requirement. Divide need by supply for the whole year, then take the largest ratio over all prefixes, then over single months. In the four districts, December alone requires at least 1,163,914 kg carried in if this is the sole source. Adding Chicago eliminates that requirement. This is a supply ceiling subject to specification and access. Exclusive access is an extreme.

* **Turkey alone** leaves at least **38,079,934 kg** to source elsewhere nationally by year end at 105 million. Even at 90 million, flat use requires at least 23,832,757 opening kg if there is no other source. Across all 17 complete rolling years beginning July 2024 through November 2025, Turkish US entries never reach 70 million. Germany clears 105 million in every one nationally, with enough cumulative flow at each month end assuming storage and perfect allocation. Even then some starts require storage capacity above six million kg.
* **China alone** leaves 2,038,587 kg outside the national 2025 entry flow. Flat use from January requires at least 19,182,752 kg opening, absent other supply. Separate from Customs, apply the [survey share inequality](steel_balance_after.md#how-much-of-the-increase-could-china-explain). All 2025 Chinese deliveries in that survey are below `193955.5 × 1366065.5 / 1213543.5` short tons. If the under-39 group is at least as large as the 45-and-up group on that same base, at most half can meet the width threshold. That means **under 99,033,931 kg**, even counting all grades in the wide group. This conditional ceiling still allows 90 million. It does not cover nonsurvey suppliers, opening stock or modification of tooling. Do not add or intersect deliveries with same-year entries.
* **Remaining interval.** Without receipts, usable stocks or commitments to others, actual unserved mass ranges from zero through the entire hypothetical need. A German alternative fits both dimensional ranges and is large enough in principle. No change of supplier is identified. Turkey, Germany or China could have sent this buyer zero kg in the code.

## What happened in food cans?

[Crown identifies its US affiliate](https://www.crowncork.com/news/new-labor-agreement-united-steelworkers-reached-crowns-toledo-food-packaging-facility). The parent's [Q2 release](https://www.crowncork.com/news/crown-holdings-inc-reports-second-quarter-2025-results) and [Q2 filing, p. 27](https://www.sec.gov/Archives/edgar/data/1219601/000121960125000036/cck-20250630.htm) report higher North American food-can volumes, up **7% in the quarter and 11% in the half**. A pet-food can line added in Dubuque and a plant closed in Mexico in 2024 affect the comparison. The [Q3 release](https://www.crowncork.com/news/crown-holdings-inc-reports-third-quarter-2025-results) and [September filing](https://www.sec.gov/Archives/edgar/data/1219601/000162828025047477/cck-20250930.htm) give a **7%** volume gain over nine months. Offline checks use the issuer releases and public mirrors of those exact 10-Q accessions.

The nine-month figure alone does not give a Q3 sign. Ignoring rounding, Q3 growth changes sign at a prior H1 share of 7/11 of the nine-month total. In the [October 21 earnings call transcript](https://www.fool.com/earnings/call-transcripts/2025/10/21/crown-holdings-cck-q3-2025-earnings-transcript/), management described roughly steady third-quarter food volume and efficiency gains. [Another transcript at 22:35](https://www.marketbeat.com/earnings/reports/2025-10-20-crown-holdings-inc-stock/) reports the same answer. Treat that as qualitative. The [annual report, pp. 6 and 50](https://www.crowncork.com/sites/default/files/2026-03/2025%20Annual%20Report.pdf#page=50) reports **5% growth** for the year.

The broad volume evidence challenges a story of pervasive curtailment. A particular US line could have stopped while other lines grew. Food-can shipments do not measure steel by gauge or US production alone. The strongest further test would link the buyer's receipts by mill and width to rejected lots, starting coil inventory and missed scheduled runs during May–September. A verified uninterrupted run on pre-fire stocks would explain resilience even with no alternate mill. A missed run with available labor, orders and no qualified coils would identify a physical shortage.

See the [buyer calculations](steel_balance_crown.py), [mirror calculations](steel_balance_fire.py) and [offline replay instructions](steel_balance.md#evidence-and-replay).
