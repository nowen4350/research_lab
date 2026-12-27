# Which US factories run short in a 180-day halt to Chinese exports?

**Check vehicle plants and their component makers first among broad industries. Check crystalline solar modules and battery cells separately.** The broad screen misses concentrated lines. For instance the electrical equipment group loses 6% of scheduled production in one scenario. A [single US battery factory](solar_battery.md) can lose 58% on a specific anode allocation. Neither number establishes an industry forecast.

Suppose new mainland Chinese goods exports to **every** destination stop for 180 days. The US can still export. No separate shipping blockade, Taiwan disruption or financial sanctions. Count domestic production forgone against a constant schedule. An imported finished product can help consumers without restoring US factory output. Results compare fractions of each line's own order. We cannot meaningfully add missing vehicles to missing watts.

## Inspect these bottlenecks

| Scope | 180-day schedule | Lost production under stated conditions | What can reverse the result |
|---|---:|---|---|
| 15 US crystalline module producers, 2025 rate | 11.23 GW | **3.90–7.22 GW** with proportional access to outside wafer production | Are 3.32 GW of unexplained receipts actually a separate stock? Full priority by day 40 suffices with importer stocks alone. |
| Sparks cell plant at its reported rate | 1,026 million cells | **594 million** with 30 days on hand and half the alternative anode flow after 90 days | Full compatible flow after 30 days suffices. The actual recipe and award are unknown. |
| US vehicle and parts group, 2024 weights | 180 full-rate days | **25.94 days** in the reference. Requesting 80% replacements after 30 days reduces this to 7.93 days. | Which vehicle variants use the same electronics and what inventory is actually at the line? |
| Responding brown fused alumina producers, **2018** rate | 46,428 metric tonnes, approximately | **15,660–18,568 t** with a 30-day buffer and two readings of other supply | 120 days removes both losses. Current output is withheld. |

The [solar and battery evidence](solar_battery.md) uses production and material quantities. Under the *same* 30 days on hand and 90-day wait, solar loses 25.01% with a switch from proportional to full priority and the battery plant loses 57.90% with half the alternative flow. A common clock still leaves different claims on other producers' supply. The [results](stop180.json) give six stock levels and six waits per example.

## Broad industry comparison

The reference credits 15 days of cargo already at sea, allocates subsequent production proportionally to standing orders and allows no new suppliers. Only critical inputs bind. Assume origin-specific variants and that the same production slots are most exposed across inputs. The middle two columns change **one** rule at a time. All losses are percentages of US scheduled output. The last column counts strict positive leaders in the wider stress test.

| Manufacturing group | Stock proxy, days | Reference | Ignore inputs below 0.1% of output cost | Request half after 60 days | First of 3,888 |
|---|---:|---:|---:|---:|---:|
| Motor vehicles and parts | 23.7 | 14.41 | 14.41 | 9.01 | 2,752 |
| Coke and refined petroleum | 9.2 | 13.42 | 1.27 | 5.69 | 683 |
| Other transport | 44.7 | 6.83 | 4.15 | 3.49 | 0 |
| Furniture and other manufacturing | 75.5 | 6.24 | 6.24 | 2.07 | 0 |
| Electrical equipment | 82.3 | 6.04 | 6.04 | 2.04 | 0 |
| Computers, electronics and optics | 76.8 | 5.86 | 5.86 | 2.27 | 0 |
| Machinery | 82.0 | 5.67 | 5.67 | 1.88 | 0 |
| Textiles, apparel and leather | 53.5 | 5.42 | 5.42 | 2.50 | 0 |
| Chemicals excluding medicines | 38.5 | 4.43 | 4.43 | 2.33 | 0 |
| Nonmetallic minerals | 46.9 | 3.71 | 3.71 | 1.83 | 0 |
| Rubber and plastics | 51.2 | 3.49 | 3.49 | 1.65 | 0 |
| Wood | 51.9 | 3.42 | 3.42 | 1.60 | 2 |
| Basic metals | 42.1 | 3.42 | 3.42 | 1.75 | 53 |
| Food, beverages and tobacco | 22.2 | 2.85 | 2.85 | 1.66 | 0 |
| Printing | 55.0 | 2.22 | 2.22 | 1.01 | 0 |
| Paper | 37.8 | 1.82 | 1.82 | 0.97 | 0 |
| Fabricated metals | 57.3 | 1.35 | 1.35 | 0.61 | 0 |
| Pharmaceuticals | 97.8 | 0.70 | 0.70 | 0.08 | 0 |

The [grid](stop180_grid.py) crosses US and foreign cover separately (half, reported proxy, 1.5 times), transit (0, 15, 30 days), rationing (proportional, home first, intermediate orders first), replacement requests (none, 50% after 60 days, 80% after 30), critical or also important ratings, both purchase floors and four rules for matching variants. Vehicles appear in the top three 3,333 times, basic metals 1,124 and other transport 1,103. No one loses output in 398 cases. **Counts depend on the chosen grid.** They carry no probability weights. Vehicle loss ranges from zero to 64.95%. No distribution of supplier behavior or inventories was fitted.

### The two front-runners

**Vehicles.** Mainland China supplies 3.47% of this industry's goods purchases by value, but 18.36% of its computers, electronics and optical inputs. If that fraction of slots needs its own variety, the direct loss in days is 0.1836 × (180 − 15 − 23.73). The network gives the same answer in this case. Cumulative misses by days 30, 60, 90 and 180 are 0, 3.91, 9.41 and 25.94 full-rate days. Giving the electronics bin alone 180 extra days of stock still leaves 9.36% loss as other constraints take over. A single binding input need not account for all preventable losses.

**Refining deserves skepticism.** Its entire reference loss traces to electrical equipment costing just 0.857 basis points of output. One critical replacement could stop a plant. A broad annual purchase flow cannot tell us whether such a replacement is due. Ignoring small purchases cuts the estimate to 1.27%. Giving domestic customers first call worldwide raises it to 19.77%. A daily model makes refining first at 14.77%, ahead of vehicles at 14.41%. This also shortens the production lag. [US plant detail](stop180-observed.json) shows crude oil accounts for 81.30% of the 2022 material bill at refineries. Check actual electrical spares, outages and service intervals before treating refining as a leader.

### Where the comparison breaks

* **Which models need which part?** Pooling qualified variants cuts the vehicle loss to 3.95%. Independent misses give 30.35% and maximally separated misses per batch give 35.75%. These are different operating rules. Repeated rematching need not be implementable for a fixed set of vehicle models. Across matched grid cases the median span of this choice is 23.20 percentage points, compared with 20.11 for replacement requests and 6.26 for US cover.
* **Who else is short?** With a quarter of normal stocks both here and abroad, vehicles lose 16.84% under a US-only embargo and 33.94% under a worldwide stop. With baseline inventories both give 14.41%. Repeating the worldwide reference on the 2022 and 2023 trade tables with 2024 stocks gives 19.04% and 16.98%.
* **What did one dollar buy?** Halving or doubling mainland quantities per unit of US spending gives 7.93% or 24.35% vehicle losses. Replacing unit values with a common price within each 2024 customs code and applying the resulting China-share odds multipliers to US buyers gives 18.98%. Restricting to industrial supplies and vehicle parts gives 42.67%. The latter applies a factor of 4.93 from just 28 matched electronics codes to an entire industry. Both transfer import composition to domestic supply and unknown buyers. Neither is a correction we can defend as a point estimate.

## Identical stock totals can reverse the ranking

Use end-2024 Census materials and supplies divided by annual material purchases, times 365. The [AIES](https://www2.census.gov/programs-surveys/aies/data/2024/AIES31BASIC01.zip) gives 12.77 days for vehicles alone, 60.29 for bodies and trailers and 34.92 for parts. The combined 23.73 days says little about a particular chip. [The crosswalk](stop180_inputs.py) uses national rows, subtracts pharmaceuticals from chemicals and reconciles each aggregate to within 0.1%. The 2022 Economic Census provides an alternative year. Prices, seasonal stocks, coverage and purchasing contracts can distort these ratios.

Hold this budget fixed. Assume no indirect misses, 15 days in transit, no new sources, fully overlapping exposed lines and the same prices per item within each class. Let D be aggregate cover and m the fraction of the budget whose placement is unknown. Keep the rest proportional. Input i costs share wᵢ of goods spending and uses a China-specific variant on fraction pᵢ of lines. Its exposed days are gᵢ = pᵢ max(0, 165 − (1 − m)D).

Before the shock assign extra input-days sᵢ with Σ wᵢsᵢ ≤ mD. Minimize the largest uncovered gap. Sort g from high to low. Every prefix implies a lower bound (Σ wᵢgᵢ − mD) / Σ wᵢ. The largest bound or zero, whichever is higher, is attainable by covering only excess above that level. Placing everything flexible in unaffected bins gives the worst case. [Rational arithmetic and an independent LP](stop180_portfolio.py) check both the budget and the optimum.

With **5%** of stock value unlocated, direct vehicle losses can be **4.41–14.53%** and refining **0–9.26%**. Either can lead. Under this generous prepositioning assumption 17.10% intelligently placed could shelter the entire direct vehicle exposure. This does not turn already purchased glass into a chip. The discriminating observation is pre-shock inventory by qualified part and user, including off-site buffers and title to lots in transit.

## Physical checks on the links

### Vehicle components and replacement imports

[The Fed's assembly series](https://www.federalreserve.gov/releases/g17/Current/ipdisk/auto_nsa.txt) implies 5,464,733 US assemblies in May–October 2026, adding monthly unadjusted annual rates divided by 12. In those 184 days China supplied 18,851 imported gearboxes in two codes (8708401110 and 8708401150) and 264,506 horns (8512300020). If each missing complete part strands at most one vehicle, the direct ceilings are **0.345% and 4.84%** respectively, before aftermarket demand, buffers and replacements. They cover only these codes. We cannot multiply the broad vehicle-and-parts screen by the assembly count.

Sintered neodymium magnets (8505110070) tell a different story. China supplied **196,449,621 of 210,508,539** imported pieces across all uses. The [industry letter](https://pimcore.theautos.org/association-update/China%20Rare%20Earth%20Letter%20to%20State%20USTR%20Commerce%20Treasury%20May%202025.pdf) and [Ford's reported Chicago interruption](https://www.ttnews.com/articles/ford-rare-earth-supply) support investigating a real stoppage mechanism. Grade, magnets per vehicle, domestic production and actual end users remain unassigned.

[The import comparison](stop180_trade.py) reconciles 17,432,585 detail rows with 586,848 summary fields across eight April and October files for 2023–26 using the [Census layout](https://www.census.gov/foreign-trade/reference/products/layouts/imdb.html). Take October cumulative consumption entries less April, retain unchanged ten-digit descriptions, units, industry and end use, require nonnegative origin flows, at least 1,000 prior Chinese units and a 25% Chinese share. When China volume fell at least 30% in 2025 versus 2024, what fraction did net growth from elsewhere cover? Clip to [0,1] and give each code equal weight.

| Matched large declines | Codes | Median offset | Also remove positive gains from Vietnam and Mexico |
|---|---:|---:|---:|
| Counts | 1,096 | 4.22% | 0% |
| Kilograms | 855 | 6.31% | 2.70% |
| Counts, end-use prefixes 1 or 302 | 46 | 22.10% | 11.15% |
| Kilograms, those prefixes | 604 | 5.61% | 2.93% |

For count codes the same selection gives 0% a year earlier and 0.08% a year later. Demand can fall, the product can change code and countries can assemble imported components. The last column is a deliberately harsh sensitivity. It establishes no relabeling. See [origin cases](chains.md) and [the reallocation study](../reallocation/README.md).

### Solar cells crossing a third country

[Ten months of origin and product checks](stop180_routes.py) reconcile all 2026 loose crystalline cell arrivals to the cumulative series. Out of **18.215 GW** through October, only 0.000481 GW carried Chinese origin. Kenya accounted for 4.364 GW, including **2.507 of 4.719 GW in October**. Keep 3.318 GW of Kenyan-origin finished modules separate. [Reporting on the processing route](https://www.businesstimes.com.sg/international/chinas-20000-mile-solar-trade-route-battled-us-tariffs) motivates a test. No lot-level evidence assigns upstream Chinese content to the US receipts.

Interpolate each month's arrivals uniformly from May 1 through October 27. Credit full estimated domestic capacity of 3.2 GW/year, March importer stocks of 1.027 GW and no additional pipeline. Remove mainland and 0%, 50% or 100% of Kenyan-origin cells. With all removed, the incremental loss at the 2025 rate is **0.084 GW**. At the faster Q1 2026 pace it is **1.902 GW**, beyond a 1.226 GW gap already present without the stop. Switching to consumption entries gives 2.005 GW extra at that faster pace. This experiment and the global wafer calculation overlap. Never add them.

For Q1, replacing reported shipments with 3.553 GW of customs arrivals reduces [the unexplained balance](solar_battery.md) from 3.323 to 1.959 GW. Even counting both loose cell codes for consumption leaves 1.733 GW unexplained. All exceed the roughly 1.60 GW extra inventory that changes the half-loss answer. The balance might reflect missing receipts, timing, population differences or inventory. Only the last explanation adds opening cover, and only if those stocks are separate and usable at the modeled start.

### Abrasives hidden inside a broad group

Of US entries for consumption in May–October 2026, China supplied **64,771 of 67,289 tonnes** of crude artificial corundum (2818101000) and **33,258 of 34,035 tonnes** of crude silicon carbide (2849201000). Only the first is used in the following balance. Silicon carbide has [other domestic production](https://www.washingtonmills.com/silicon-carbide) and different uses.

[USITC 5645](https://www.usitc.gov/publications/701_731/pub5645.pdf#page=42) reports 103,778 short tons of 2018 refined brown aluminum oxide output, about 94,146 metric tonnes. [The calculation](stop180_lines.py) gives those firms every tonne of non-China crude supply (2018 customs 28,304 or [USGS](https://pubs.usgs.gov/myb/vol1/2018/myb1-2018-abrasives.pdf#page=8) 34,200), plus 12,500 as a generous US and Canadian production allowance. This can double count Canadian shipments and credits every grade at perfect yield. Hold flows constant with no other material, recycling or new expansion. Even then 30 days of starting material including prior cargo leaves 34–40% of that historical order uncovered.

Using the same generous rounding rule with [2025](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-abrasives.pdf) and [H1 2026](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/mis-2026q2-abras.pdf) flows gives annualized production thresholds of 34,009 and 42,275 tonnes at 30 days of cover. Actual current output must be compared to those thresholds. The wider abrasive products industry carried 124 days by value in 2024. Applying that proxy to crude would erase the historical losses.

## Test against a milder event

[Protocol](stop180-protocol.md), [frozen predictions](stop180-screen.json) and [digest](stop180-freeze.json) were committed at `cecf53b` before computing these scores. The revised data and the tariff episode were already known. The criterion was at least 60% pairwise ordering accuracy and an improvement over purchase shares for **both** outcomes, with enough matched groups. [Results](stop180-validation.json) do **not** meet the joint criterion.

* May–October 2025 versus 2024, [Fed seasonally adjusted output](https://www.federalreserve.gov/releases/g17/Current/ipdisk/ip_sa.txt). Correct on 58/91 industry pairs (63.74%) versus 49/91 for purchase shares. Leave one group out and the score spans 60.26–71.79%. The direct-only rule scores equally well. Vehicle output actually rose 0.54%. The earlier-year comparison scored 35/91.
* Census plant survey table 3b, average Q2–Q3 change in material shortage responses. Only seven complete groups of 11, below nine required. Just 6/21 pairs agree. The check on insufficient orders scores 31/55. These are reasons reported by responding plants. They do not measure missing output.

Pairs reuse groups and cannot be counted as independent trials. Pre-buying, trade diversion, demand and financing can dominate a milder event. We have no empirical warrant to promote the 3,888 cases to a posterior or to assume that adding upstream links improves the prediction.

## Model and proof checks

The [earlier economy study](economy.md) supplies the [FIGARO reader](figaro.py) for [50 areas and 64 industries](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/naio_10_fcp_ii4?format=TSV&compressed=true). Model farms, mining and manufacturing as 22 goods groups. Leave other orders in the competition for supply. The [published ratings](https://zenodo.org/api/records/5881855/files/covid19inputoutput.zip/content) from [Pichler and colleagues](https://pmc.ncbi.nlm.nih.gov/articles/PMC9472492/) concern roughly two months without an input, ignoring stocks. Our block contains 111 critical pairs, 50 important, 322 other and one missing. Transferring these ratings and UK stock proxies to other economies for six months is uncertain. US manufacturing uses its own materials data. Other US goods use the UK proxy. Equal basic-price shares stand in for normal quantities within an input group.

[Each 15-day step](stop180_network.py) releases goods at the previous step's production rate. The first step starts at full supply except where transit has expired. Keep Chinese domestic production and demand fixed. Each buyer stores eligible alternatives separately from the variant normally bought from China. Serve at most the normal batch, bank unconsumed stocks and allow no catch-up. Misses on different inputs overlap fully, independently or as little as possible within that batch, or the two stock bins pool. Nonbinding inputs deplete in proportion to eligible stocks. This is a model of constrained capacity with standing orders. There is no price or demand clearing.

In substitution cases buyers request the preset fraction after qualification, splitting requests across known surviving suppliers by prior purchases. Orders compete for at most 10% of each supplier's remaining final sales, with home and foreign pools separate under domestic priority. The supplier gives up those sales. We observe neither refusals nor counteroffers. The model has no new entrants. Test with accepted shares, rejected bids and production logs before treating an apparent offer as a substitute.

For a single input, let r be required daily flow, b baseline supply per day, e additional daily supply after a wait d and S usable starting stock in the same units. With sufficient storage and expiring slots the least loss is

```text
max(0, d(r − b) − S, 180(r − b) − (180 − d)e − S),   0 ≤ d ≤ 180.
```

[QualifiedFlow.sharp and budget](../../proofs/ResearchLab/Economics/QualifiedFlow.lean) establish attainability and necessity for the two phases. [ExportPause.Order.test](../../proofs/Studies/ExportPause.lean) uses nonnegative integers after exact scaling. `solar_deadline` and `solar_half` test GW and inventory, `battery_deadline`, `half_award` and `late_supply` test millions of cells. Starting full replacement one day after inventory expires loses one day's cells even with enough cumulative supply. `direct_ten_percent` separates vehicle and petroleum **direct-only** losses at 18 days. `abrasive_third` checks the historical tonnes. The `Order.stamp` and `certificates` declarations encode all [thirteen schedules](stop180-rates.json), which agree across [rational arithmetic, daily LPs](stop180_certificates.py) and [Lean](../../proofs/CheckStop180.lean). These theorems leave the inputs and multi-industry dynamics open to challenge.

## Replay

Run `just verify-stop180` with cached packages and `just verify-proofs` with the pinned Lean environment. Then `just verify-stop180-data .local` rechecks the [44 inputs and nine literature queries](stop180-files.json), the [13 companion files](solar_battery_inputs.json), source passages, [customs and inventory observations](stop180-observed.json), [retrospective test](stop180_compare.py), [stock allocations](stop180_portfolio.py), rates and full scenario grid. The retrospective screen is the only prespecified comparison. Alternative conversions, routing, micro cases and stock placement are exploratory. The first useful new evidence would be dated orders by model, rejected as well as accepted alternatives, stock by part and actual hours lost at the same plant.
