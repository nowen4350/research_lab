# Can China replace lost US shipments?

**We can estimate how often foreign shipments covered a loss for an HS6 product. We cannot tell which Chinese buyers had qualified substitutes.** In 2022–24, outside tonnage rose in 353 of 1,096 measured losses. It covered at least half the US decline in 300 and all of it in 278. A prior-year model of suppliers and routes predicted full coverage worse than a single historical rate in the pooled test. It lost to a simple baseline in every year.

The best information came **after** the initial loss. In the following year, outside suppliers still covered the original gap in 156 of 255 previously covered cases. Only 86 of 619 initial shortfalls caught up. Some of the apparent persistence accompanied a US recovery. Only 61 of the 255 passed a stricter check requiring both a continuing US loss and enough sustained growth from the same origins.

The [tariff decision](tariff-choice.md#which-alternative-was-available) depends on what a buyer could have obtained by a deadline. Aggregate shipments leave that probability anywhere in **[0, 1]**. A qualified seller might never be called on when demand falls. A new buyer taking a different grade can raise aggregate shipments even if the original buyer cannot switch. Both stories fit these data. A game can use the frequencies below for **observable market transitions**. A prior over private buyer types needs a separate, reviewed link from orders to shipments.

## A prior for observable events

These are frequencies for product-years in one country. Every eligible HS6-year has one vote. The prior uses training outcomes only. The last column checks transfer and never enters the function. Bounds assign unknown outcomes adversely in each direction, allowing for nonnegative missing mass. They cover missing observations in the specified sample only. They say nothing about later shocks or differences between buyers.

| Event | Training 2019–21 | Training bounds | Test 2022–24 |
|---|---:|---:|---:|
| US loses at least 30% | 1,675/4,379 · 38.3% | 38.2–38.3% | 1,421/3,898 · 36.5% |
| Outside rises given loss | 601/1,319 · 45.6% | 45.3–57.3% | 353/1,096 · 32.2% |
| At least half covered given loss | 517/1,319 · 39.2% | 38.9–52.3% | 300/1,096 · 27.4% |
| Full given loss | 474/1,319 · 35.9% | 35.7–49.7% | 278/1,096 · 25.4% |
| Loss and less than half covered | 802/4,023 · 19.9% | 18.3–23.4% | 796/3,573 · 22.3% |
| Catch up after an initial shortfall | 173/773 · 22.4% | 19.1–33.8% | 86/619 · 13.9% |
| Retain coverage after initial full | 285/403 · 70.7% | 58.3–75.9% | 156/255 · 61.2% |

The last two rows use the **follow-up** year, so their initial losses begin in 2018 and 2021 respectively. Joint risk uses observed non-losses and fully measured losses. Multiplying the first row by one minus the third would silently change its denominator.

The [offline function](trade_signal_prior.py) and its [sufficient counts](trade_signal_prior.json) need only standard Python. Run with `PYTHONPATH=.:research/capital-worlds`.

```python
from datetime import date
from trade_signal_prior import Base, evidence

pooled = evidence(date(2026, 1, 22))
assert pooled["rates"]["full_given_loss"]["yes"] == 474
prior = evidence(date(2022, 1, 1), Base(2021, 20_000, 80_000, 100_000), retrospective=True)
assert prior["pre_loss_us_weight_share_percent"] == "at_least_20"
```

Supply a completed base year, US kg, other kg and US dollars for a fully weighed, eligible product. The caller checks the menu and completeness. Omit the base for the pooled comparison. The optional band refers to the **pre-loss** year, even for catch-up. Annual labels must end before the request year and by the supplied base year. The model evidence stops in 2021. The 2018 pilot is opt-in for immediate outcomes with `include_pilot=True`. A date before the archive release requires `retrospective=True`. This reconstructs earlier shipments with revised records. It cannot recreate the information available to a policymaker on that day.

## Measurement

Use [CEPII BACI HS17 V202601](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/baci_webpage.html), annual members 2017–24. The [old ledger](target-inputs.json) identifies the same archive used there for 2017 only. Its internal `Readme.txt` dates the release to 22 January 2026. The newest year can be revised. BACI reconciles partner reports. Its source, [UN Comtrade, can estimate missing quantities](https://unstats.un.org/unsd/trade/events/2017/comtrade-data-fair/presentations/IMTS%20Trade%20Data%20Processing-22Sep17.pdf#page=11). A complete weight here means a numeric field, with no assurance that someone weighed that shipment. The [reader](trade_signal_data.py) and [SQL](trade_signal.sql) check flow direction, tonne and thousand-dollar precision and store integer kg and dollars. Country codes 842, 156 and 392 denote the US, China and Japan.

Hold the [original tariff menu](tariff-protocol.md#menu-and-training) fixed. Of 4,715 HS6 groups sold by the US to China in 2017, 3,862 had a unique manufacturing NAICS in the [Census export concordance](https://www.census.gov/foreign-trade/reference/codes/concordance/index.html). Requiring 20 covered establishments across at least five counties lying wholly in single districts leaves 3,836 groups across 282 industries. The [crosswalk](tariff_inputs.py) serves only to define this universe. Establishments, countries of origin and existing routes do not measure spare plant capacity. Selection on 2017 sales favors incumbents.

Let U be prior US tonnes and A the sum from all other exporters to China. Require U ≥ 10 tonnes, at least $100,000 from the US and complete starting weights. In year t, D = U − US(t) and G = others(t) − A. A loss requires D ≥ 0.30 U. A net gain means G > 0, half means 2G ≥ D and full means G ≥ D. Entrants count. Declines anywhere else in the outside group are debited. Flows in the reverse trade direction are separate. An absent supplier counts as zero only when the product is reported. A recorded flow without mass is unknown.

**Full is exactly the event that total import tonnes did not fall, conditional on a US loss.** This identity is why demand, timing, rerouting and mix matter. The [event code](trade_signal_events.py) and a [separate archive pass](trade_signal_balance.sql) using the total instead of the two changes agree on all seven annual comparisons over 30,524 reporting product-years.

| End year | US observed | US losses | Fully weighed losses | Net gain | Half | Full |
|---|---:|---:|---:|---:|---:|---:|
| 2018 pilot | 1,663 | 512 | 405 | 193 | 171 | 156 |
| 2019 | 1,590 | 722 | 558 | 240 | 204 | 190 |
| 2020 | 1,413 | 549 | 432 | 187 | 159 | 143 |
| 2021 | 1,376 | 404 | 329 | 174 | 154 | 141 |
| 2022 | 1,416 | 513 | 395 | 105 | 93 | 87 |
| 2023 | 1,273 | 462 | 363 | 117 | 99 | 90 |
| 2024 | 1,209 | 446 | 338 | 131 | 108 | 101 |

In the test losses the median US fall was 95.841 tonnes. The median outside change was **−269.070 tonnes**. Crediting between zero and D on each product-year separately gives a mean covered fraction of 27.9%. Weighting by D gives 1,135,320 of 3,608,928 tonnes, or 31.5%. Ten losses account for 53.5% of those lost tonnes. Annual mass coverage was 7.5%, 26.3% and 58.9%. Equal chapter weights give 25.2% pooled. Repeated losses can concern the same product. This sum neither measures distinct orders nor values scarce inputs.

## After a loss

Keep the initial A and D fixed. Let H be the **next** year's change in outside shipments from the loss-year level. New growth covers an amount D when H ≥ D. The market reaches the original target when G + H ≥ D. If the rest of the market initially contracted, H may clear D while G + H still misses. The [follow-up accounts](trade_signal_balance_results.json) keep both tests.

| Losses in 2021–23 | Eligible | Next year known | H positive | H ≥ D | G + H ≥ D | Both tests | Original target and US still down ≥30% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initially short | 769 | 619 | 252 | 178 | 86 | 85 | 65 |
| Initially full | 318 | 255 | 92 | 80 | 156 | 80 | 111 |

Of 178 large rebounds after a shortfall, **93 still left a shortfall**. The 213 missing follow-ups allow 11.2–30.7% catch-up and 49.1–68.9% retention. For the previously full group, credit each origin with the smaller signed change relative to its pre-loss level across both years. This keeps declines in either year. The sum covers D in 83 of 255 cases, 61 with a continuing US loss. Different factories or products within a country can still account for the result.

Restricting initial losses to 2022–23 leaves 65/468 catch-ups and 82/140 retained. Only 30/140 retained the same-origin floor with US shipments still low. Of 87 full cases in 2022, 58 had outside weights for both subsequent years. Of those, 25 stayed full in both years and 13 also had both US volumes at least 30% below the starting level. Two years is the longest common follow-up available for that cohort.

## Frozen comparison

The [protocol](trade_signal_protocol.md) and [fit](trade_signal_fit.py) were committed at `f93a411` after inspecting outcomes through 2021. We committed the [2022](trade_signal_2022.json), [2023](trade_signal_2023.json) and [2024](trade_signal_2024.json) digests at `aaed944`, `74cb3d3` and `d91c38a` respectively before opening each outcome member. All 310,176 probabilities were locked before scoring. Test years entered later predictions only as lags. Every eligible code received its predictions before selection on the US loss. All scale denominators and standardization parameters were available from earlier slices. These are retrospective tests within one vintage.

Fit ridge logistic models on China outcomes ending in 2019–21. Simple rules use the pool, HS2 chapter, outside origin count, US share and relative depth, local flows, or local flows plus chapters. Local includes sizes, unit values, value share, previous changes and missing-history flags. Supply adds concentration, prices near the US unit value, possible transit markets, route dependence, shipments elsewhere, past changes in world trade and continued sales. Elsewhere excludes destinations China, Japan and the US. World flows also exclude those three exporters. For follow-up, prior full status is an extra baseline and local models can use the observed loss and coverage margin.

Lower Brier score means smaller squared probability error. Gain is the best simple score minus supply's. Reselecting the best baseline after seeing the outcomes favors the baselines. The [scorer](trade_signal_score.py) resamples whole HS2 chapters 5,000 times, preserving years and reselecting each time. The range shows the 2.5th and 97.5th percentiles. Shared shocks across chapters and only three years limit inference.

| China outcome | Best simple rule | Simple | Supply | Gain | Chapter range |
|---|---|---:|---:|---:|---:|
| US loss | Local | .21334 | .21274 | +.00061 | −.00229 to +.00276 |
| Outside rises given loss | Count | .23579 | .24108 | −.00529 | −.01361 to −.00062 |
| At least half | Pool | .21278 | .22248 | −.00970 | −.01748 to −.00438 |
| **Full** | **Pool** | **.20049** | **.21014** | **−.00965** | **−.01726 to −.00408** |
| Following-year original target | Local plus chapter | .15262 | .15415 | −.00153 | −.00389 to −.00007 |

The primary test required +.002, a positive lower endpoint and wins in two years. The three annual full gains were −.00261, −.01648 and −.01173. Equal chapter weights gave −.00985. Dropping any one of 76 chapters left −.01090 to −.00837. Adding breadth, routes or history separately to local plus chapter gave .20694, .20888 and .20884. Even removing the realized mean error from each score after the fact left supply worse than the pool (.19686 vs .18931). See [all scores and calibration bins](trade_signal_results.json).

### What survived a different starting level

Local did beat the best of pool, chapter, count and share for **loss** by .01250, chapter range +.00741 to +.01700. Within the same year and chapter it ranked a loss above a non-loss in 69.6% of 51,902 pairs, counting ties halfway. Some of this was a reversal from an unusually high starting level.

In an exploratory check, 602/1,199 cases after a prior US increase of at least 30% lost at least 30% next year. Of those 602, 212 still ended at or above the level two years earlier. After a prior change within 10%, losses occurred in 169/596. Require the new volume to be at least 30% below **both** earlier levels and the contrast reverses to 265/1,199 vs 157/596. On the same 3,869 cases with positive earlier US weight, the frozen local ranking falls from .693 to .582.

For full coverage, supply ranks at .550 over 4,185 within-chapter-year pairs. On 920 measured losses with an earlier positive outside base and known earlier total, 231 held the latest total and 150 held both earlier totals. The same supply ranking fell from .553 to .503. For follow-up, Brier fell from .21289 pooled to .16192 using initial status alone and .15262 using local flows with chapters. Following-year local ranking was .785 overall, .589 within previously full and .661 within initial shortfalls. Much of that distinction was known as soon as the first loss and outside change were measured.

### Depth and a return from other destinations

The share bands express a mechanical hurdle. When A is large relative to U, small changes in outside sales can cover a large fraction of a US loss.

| Pre-loss US share of import tonnes | Training full | Test full |
|---|---:|---:|
| Below 5% | 270/642 · 42.1% | 147/574 · 25.6% |
| 5% to below 20% | 156/412 · 37.9% | 92/297 · 31.0% |
| At least 20% | 48/265 · 18.1% | 39/225 · 17.3% |

The first two bands reversed. Ten or more outside origins yielded 254/1,003 full cases against 24/93 with fewer. High concentration (sum of squared outside mass shares ≥ .5, including zero outside base by convention) yielded 63/229 against 215/867. These are unadjusted splits. Neither a long list of origins nor a small US share establishes adaptability.

A second [protocol](trade_signal_transfer_protocol.md) at `90df141` asked whether a supplier that had shifted sales away from China might shift them back. The [code](trade_signal_transfer.py) pairs its prior fall in China with its own rise elsewhere, taking the smaller mass, and also measures the opposite direction. This adds to a local baseline recording supplier turnover. The extra 819 HS6 groups have only numeric manufacturing assignments but missed the original screen, including 359 with multiple industries. We had examined their early years. The [digest](trade_signal_transfer_lock.json) at `4bb8879` seals 15,846 predictions on these additional products before scoring. Years and world shocks are shared.

In the [extra sample](trade_signal_transfer_results.json), 223/584 experienced a loss, 42/178 measured losses were full. Redirection scored .17964 against .17724 for local plus chapter. It lost in every year, with a pooled chapter range of −.00965 to +.00082 for the gain. Its improvement over turnover alone on the original menu (+.00218, post hoc) reversed here (−.00090). The original supply model gained .00220 here, but with a range of −.01170 to +.01109 and an equal-chapter loss of .00447. Only 14 chapter-year cells allowed within-cell ranking. The previous year's original-menu rate and replaying 1,317 paired proportional shocks on the new bases scored .20034 and .18954.

On the original menu, 47/278 full cases survived crediting only gains matched by the same supplier's simultaneous decrease elsewhere, with all declines still charged. Requiring evidence of the reverse shift in the preceding year left nine. In the extra groups these counts were 10/42 and one. This stress excludes suppliers expanding output and new entrants. Even a pass leaves the identities of orders unknown.

## Rival explanations

These [diagnostics](trade_signal_checks.json) are exploratory. Current-year world changes, prices, movements through particular origins and follow-up outcomes enter interpretation only.

**Measurement and selection.** Of 5,777 test bases meeting US floors, 1,873 lacked some outside weight. Only 0.080% of outside base dollars across the 5,777 were unweighed, but one missing shipment excludes a line. Of 3,904 eligible bases, six had unknown US outcomes. Another 325 actual losses lacked complete outside changes. In 95 of those 325, the known mass alone suffices. With nonnegative missing kg, at least 373 and at most 609 of up to 1,427 possible losses could be full. This gives **26.1–42.7%**, for a wider population than the 25.4% complete-case estimate. Allowing incomplete starting weights as well widens it to 18.0–49.6%. Unknown starting US weights and unrecorded trade lie outside these bounds.

On the 1,421 known losses, allow either binary outcome whenever unlimited missing mass permits both. Supply's gain over the **fixed pool** can then range from −.02426 to +.00932. Under a deliberately loose cap of 1,000 times observed current market kg per dollar on each missing dollar it stays negative, −.01234 to −.00461. This is a sensitivity assumption. It neither imputes labels in the benchmark nor identifies an economic maximum. Allowing up to 1% missing outside value at both dates and summing only known kg gives 497/1,973 full.

Changing the loss cutoff to 20% or 50% gives 347/1,343 and 184/699 full. Dropping size floors gives 611/1,948 and raising them to 100 tonnes and $1 million gives 115/519. Excluding US exits gives 269/1,061. Excluding the newest release year gives 177/758. Of 1,096 mass losses, 749 were also 30% dollar losses, while US value held or rose in 153. Prices, grades, exchange rates and statistical estimation can all separate weight from value.

**Demand and selection into losses.** Match with replacement to a product in the same chapter and year with US shipments within 10% of unchanged. Minimize squared distance normalized by permitted differences in starting US kg (factor four), US share (five percentage points) and previous outside change divided by the sum of levels (.20). Apply the loss case's proportional US gap to the comparison product's own starting US mass. Its outside gain alone clears that hypothetical hurdle in 102/314 pairs, against 80/314 actual cases. Dropping one chapter gives a gap from −7.9 to −4.1 points. Halving the share and trend limits and using a factor of two gives 28/98 against 15/98.

Only 314 of 922 cases with usable history matched, using 145 distinct control-years. Of the pairs initially short on both sides with a potential follow-up, 69/125 have the next outside weights. Six actual and 22 hypothetical gaps closed. Attrition and control reuse limit this comparison.

**Can the choice of matches reverse the answer?** Yes. Without reusing a control-year, the 603 admissible pairs allow at most 159 disjoint matches. Minimize total distance at that size and there are 14 fewer successes among loss cases. Across all such maximum-size assignments, the difference ranges from **33 fewer to 15 more**. The tighter rule leaves 64 disjoint pairs and 5 to 13 fewer successes in every assignment. The [matching check](trade_signal_diagnostics.py) deliberately uses outcomes only for the endpoints. It separately verifies maximum size and passes exhaustive checks on 4,095 nonempty signed two-by-three graphs. Stable US demand can select expanding markets. This exercise shows how often ordinary growth clears the hurdle. Conditioning on current total imports would select the full outcome by construction.

**World shocks.** Use non-US exports among the other markets, excluding China and Japan as exporters too. With positive totals and at most 1% missing by value at each date, 244/983 are full. Replacing A in the hurdle with A times the contemporaneous outside-world growth factor changes this to 291. It raises the count from 147 to 228 during contractions and lowers it from 97 to 63 during expansions. A shrinking world denominator can make a shrinking Chinese market look relatively strong.

The [independent pass](trade_signal_balance.py) also tracks US sales to those other destinations, even if its China route ends. Require positive measured final sales, at least ten tonnes initially in each foreign series and the same 1% value limit. Among 940 comparable losses, 337 coincide with US increases elsewhere at least as big as D. In the opposite case of a ≥30% US decline elsewhere and other exporters flat or up, coverage is 11/40 against 83/292 without that US decline. Training gave 35/81 and 209/536. Tightening the missing-value limit to 0.1% leaves 6/28 vs 53/192 in the test. Requiring all world weights leaves **one** test loss overall. A widespread US fall can still reflect changes in demand for US varieties.

**Mix and transit.** Crediting every origin's gains while ignoring all declines would make 836 cases look full instead of 278. Starting with net growth, keep all debits but remove credits from Hong Kong, Macao, Singapore, Vietnam, Mexico and the Netherlands as a scenario. That leaves 246. Separately debiting contemporaneous US shipments into each growing supplier up to its gain leaves 231. A known inflow with missing weight can erase the entire credit. Requiring the new supplier unit value within a factor of two of the original US unit value leaves 104. Requiring an incumbent leaves 251. All restrictions together leave 74. The six locations are a stress list. These exercises neither establish transit nor rule it out, and unit value is a crude compatibility check.

## Tariffs and vehicle counts

[Chinese list timing](tariff-test.md#what-took-effect) offers context for observed trade shocks. For any July or revised August 2018 subline, comparing 2017 with 2019 yields 64/107 US losses and 23/54 full. From 2018 to 2019, groups on the September 2019 list had 154/349 US losses, against 260/591 in the December-only deferred group. Coverage was 54/131 vs 61/189. Partial-year exposure, prior measures, anticipation, selection of products and different sublines preclude a causal reading.

For a separate exploratory check pool spark-ignition passenger vehicle groups 870323 and 870324, above 1.5 litres. They miss both manufacturing menus. The [MFN schedule](https://gss.mof.gov.cn/gzdt/zhengcefabu/201805/P020180522506508786661.pdf) cut all 20 national lines in rows 27–46 from 25% to 15% on 1 July 2018. Nine had extra US duties from [6 July](https://gss.mof.gov.cn/gzdt/zhengcefabu/201806/t20180616_2930325.htm) and eleven from [23 August](https://gss.mof.gov.cn/gzdt/zhengcefabu/201808/t20180808_2983770.htm). The [January suspension](https://gss.mof.gov.cn/gzdt/zhengcefabu/201812/t20181214_3093439.htm) covered those same 25-point additions, [continued in April](https://gss.mof.gov.cn/gzdt/zhengcefabu/201903/t20190331_3209704.htm) and [remained in force in December](https://gss.mof.gov.cn/gzdt/zhengcefabu/201912/t20191215_3441954.htm).

Use [UN Comtrade China imports](trade_signal_motors_inputs.json) in original H5. Subtract the US partner from World. The [item unit and estimation convention](https://unstats.un.org/unsd/trade/EG-IMTS/EG-IMTS%20197.8%20-%20UN%20Comtrade%20Quantity%20Report.pdf#page=2) and [data fields](https://comtradeplus.un.org/es/reference-tables?table=dataitem) distinguish a flagged estimate from an aggregate. The 2017 annual and October probes for 870323 flagged item counts, so no 2017 item comparison. In 2018–19 the 52 US reported records and 52 World aggregates have unflagged integer item counts. All eight annual product-partner totals match their twelve months. Weight was marked estimated in all 52 records in 2018 and two in 2019.

| Change in pooled items | US | Other origins |
|---|---:|---:|
| Q1 to Q4 2018 | −16,463 | +471 |
| Q4 2018 to Q1 2019 | +2,211 | −36,344 |
| Q1 2019 from a year earlier | −14,252 | −35,873 |
| Q2 | −13,565 | +51,774 |
| Q3 | −23,053 | −96,686 |
| Q4 | +11,272 | −30,003 |
| Full 2019 from 2018 | −39,598 | −110,788 |

In the [vehicle results](trade_signal_motors_results.json), annual US items fell **22.85%**, while BACI US tonnes fell **53.62%**. Only one measure triggers the loss rule. Outside items fell 14.21% and known outside tonnes 41.67%, with two outside weights missing in 2018 and one in 2019. BACI reconciles trade reports and can share inputs with these declarations. The discrepancy does not identify which measure reflects a buyer's loss. Neither Q1 versus Q4 nor year-over-year comparisons isolate the tariff effect.

## A different buyer country

With the same BACI menu and China-fitted rules, Japan had 1,048/3,321 US losses and 270/825 full. Local scored .21626 against supply's .22529. The matched comparison gave 85/250 full against 102/250 hypothetical. This checks country transfer, with considerable overlap in products, suppliers and shocks.

For a different year and finer products, use Japan Ministry of Finance [Commodity by Country imports](https://www.customs.go.jp/toukei/info/tsdl_e.htm). The [national protocol](trade_signal_japan_protocol.md) at `6c7e3a7` followed the BACI test. The [lock](trade_signal_japan_lock.json) at `390cd9b` records 23,086 probabilities before fetching the [2025 declarations](trade_signal_japan_holdout.json). The [training inputs and definitions](trade_signal_japan_inputs.json) cover 2022–24. Fit for 2024 using 2022–23 histories and score 2025 using 2023–24. Earlier Japanese records may feed BACI too.

Use fixed December files, sections VI, VII and XV–XVIII, chapters 28–40 and 72–92. This industrial comparison includes some unprocessed goods. Sum [countries of origin](https://www.customs.go.jp/toukei/sankou/howto/faq.htm), US code 304, within a numeric national nine-digit line reporting second unit KG. Require 10,000 US kg and ¥10 million CIF at baseline. Keep reported zeroes, which can reflect truncation. Check all three annual sums against the months across 201,039 rows. Exclude masked codes. Six of 1,244 eligible lines lack a follow-up. Of 1,238 observed, 309 lost at least 30% in kg, 174 had an outside gain, 152 reached half and 144 reached full. Excluding entire chapters with masks gives 69/142 full.

Adding monthly presence, concentration and regularity scored .26385. The strongest locked comparison was the earlier China share bands at .25301. The gain was −.01084, range −.02405 to +.00031 in 5,000 HS4 family resamples. The gain remained negative omitting each industrial section. Even the China bands lost to an unregistered constant 50% (.25000). For a **previously observed** loss, initial status helped. In 2025, 97/119 retained and 55/227 caught up, with Brier .17895 by status against .26477 pooled. See [national results](trade_signal_japan_results.json) and the [independent SQL check](trade_signal_japan.sql).

Three physical challenges change the interpretation.

* **Units.** Of 299 lines with both KG and NO ([item counts, page 3](https://www.customs.go.jp/hakodate/12toukei/07nenpyou/boueki-nenpyou2023.pdf#page=3)), 97 had a US kg loss and 94 had a US item loss. Of 67 with both losses, 25 were full on both measures, 11 only in kg, 10 only in items and 21 in neither. A further 14 kg successes lacked an item loss.
* **Timing.** Of the 144 annual successes, 106 covered cumulative US shortfalls at each quarter end, comparing like months. Only 43 covered every US-down quarter separately without carrying earlier gains. Neither test measures order deadlines or opening inventory.
* **Mix.** Aggregate only HS6 groups with stable membership and units among observable sublines. Of 59 losses in multi-line groups, 29 looked full. Just 15 offset each losing national subline individually. Finer classifications can still contain different specifications.

## The next falsifier

Before any restriction, buyers and sellers may privately know qualifications, inventories and unused commitments. A policymaker or outside analyst may see only earlier trade. After a restriction both sides can change orders, defer delivery, pay more or stop buying. Customs sees completed cross-border shipments. Domestic sourcing, failed requests, customer identities, ownership, plant bottlenecks and deadlines remain hidden. Conditioning on successful imports or voluntary disclosures can make access look easy precisely because rejected buyers disappear.

The most useful next evidence would be a buyer's complete order book around a documented US plant interruption. Freeze required grade, acceptable delivery date, substitute approvals, inventory, quantity and incumbent offers **before** the disruption. Retain rejected offers and cancelled orders. Compare incremental, timely, same-specification deliveries among affected and unaffected buyers, including rationed nonparticipants. A large share of genuine fills without country-level growth, or apparent country fills with continued order failures, would directly break the bridge to physical access. The [earlier alternatives study](../reallocation/alternatives.md#what-would-count-as-evidence-of-a-dependable-alternative) motivates this distinction. [Capacity](../../frontier/questions.md#capacity-alternatives), [redirection](../../frontier/questions.md#capacity-redirect) and [policy leverage](../../frontier/questions.md#worlds-power) remain separate questions.

## Replay

The [release](../../releases/trade-signal-v1.json) records the exact code and input digests. Run `just replay trade-signal-v1 trade-signal` for the public checks, `just replay trade-signal-v1 trade-signal-data` with a restored archive, and `just replay trade-signal-v1 knowledge` for the graph.

Run `just verify-trade-signal` for the public results and 39 numerical tests. Run `just verify-trade-signal-data .local` to rebuild from 107 archived inputs. The individual commands below assume the repository root and the cached numerical environment. The first command after setup checks the aggregates without raw inputs. The full pass recomputes the prediction hashes and requires exact JSON equality, including the training-only counts, stresses and independent audits. A failed predictive test is a result. A changed digest, missing sample or arithmetic discrepancy fails the replay.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:research/capital-worlds
S=research/capital-worlds
run_signal() { uv run --locked --offline --with numpy==2.5.5 --with scipy==1.18.1 python "$@"; }
run_signal "$S/trade_signal_replay.py"
run_signal -m pytest -q "$S"/trade_signal*exercise.py
run_signal "$S/trade_signal_replay.py" --root .local/tariff-test/v1
run_signal "$S/trade_signal_replay.py" --pin-spec
```

Pass the actual read-only tariff directory to `--root`. The [entry point](trade_signal_replay.py) expects `jp/` and `motors/` under `.local/trade_signal/v1/` unless `--supplements` names a different parent. The proposed input list selects 17 original tariff files, 29 national Japan files and 61 policy and vehicle files, 107 distinct digests covering 870,418,100 bytes. Pin only those paths. Live downloads, projection receipts, private notebooks, logs and forecasts are unnecessary for replay. Raw Comtrade responses include volatile metadata. Use the archived bytes.

For the local literature check, `lab-papers --json search QUERY --scope abstract --limit 5` used both indexes, newest first, all years and no text-availability restriction. Snapshots were `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`. The query `"trade diversion" China` used limit four and returned pmid:34826071, pmid:35722135 and pmid:27652076. The queries `"tariffs" "rerouting"` and `"trade war" "reallocation"` returned arxiv:2612.02530 and arxiv:2606.30685 respectively. No hits for `"trade war" "substitution"`, `"BACI" "trade" tariffs`, `"automobile" "trade war" China`, `"vehicle imports" China tariffs`, `"China" "car imports" tariff`, `"Japan" "trade diversion" imports` or `"trade war" "rerouting"`. These limited indexes supplied no buyer qualification panel or quantitative premise. The cited source records and official definitions carry the measurements.
