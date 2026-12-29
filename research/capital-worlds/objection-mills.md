# Which slab orders compete for the same tonne?

[Study](objection-supply.md) · [Accounting](objection-reconstruction.md) · [Schedules and cuts](objection-allocation.json) · [Dimensions](objection-geometry.json) · [Production and delivery](objection-cadence.json)

## The reservation hypothesis

California Steel Industries (CSI) is exceptionally informative. Its [letter on request 5348, p. 2](https://downloads.regulations.gov/BIS-2018-0006-5348/attachment_2.pdf#page=2) describes 24 approaches to domestic suppliers during 2016–17 and three purchases. The [U.S. Steel response, pp. 3–4](https://downloads.regulations.gov/BIS-2018-0006-13393/attachment_2.pdf#page=3) claims full capacity for the individual request and separately objects to an aggregate of over 33,865,000 net tons. The [court opinion pp. 5–9](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=5) records a combined **2.3 million metric tonnes** sought across sources and leaves unresolved whether CSI narrowed the menu or reduced all requests proportionally. [The court subset](objection-court.md) is smaller again. These are nested questions.

A strong strategic restriction would charge the seller immediately for **all** tonnes on each affirmative response and stop further full claims once no feasible joint schedule remains. This has consequences even without fitting a model.

- The 238 requests directly matched to U.S. Steel's 100% responses with identical 24-element ranges total **28,469,000 t**. If calls begin anywhere in the first 30 days after posting and end one year after each start, all must fit between May 17, 2018 inclusive and July 6, 2019 exclusive. Even granting 17 million net tons a year in all four domestic works throughout, empty mills, no idle furnaces and perfect substitution across grades, the interval supplies **17,534,763 t**. The excess is 10,934,237 t.
- There were 69 later requests in the same four product codes posted after July 6 through November 1, 2018. U.S. Steel made a current affirmative objection on 63 of them, 48 outside CSI. Eight full responses can also be verified directly. With an extra 15 days of separation it is 39 of 43. At 60 days separation it is zero of two. [Check the changing support](objection_evidence.py).
- Hence the literal reservation rule fails under its assumptions. The cumulative entries did not shut down subsequent objections. These are postings ordered by a rule-based proxy for the response clock. The regulator could see overlapping applications, substitutes and disputes over capacity. The combined-need explanation is much more plausible than simultaneous exertion of every exclusion quantity.

The 423 opposed requests in the [four-code census](objection-reconstruction.md#check-the-native-fields) are 36.291 Mt. All say 100% unavailable. CSI alone accounts for 269, 29.023 Mt but only 143 distinct chemistry and basic dimension profiles. The sum of its reported past consumption is 1.794 Mt. Some filings have zero history. A history cap may discard new business and count the same past purchases more than once.

## Common units and dated production

All computations convert declared kg to metric tonnes by dividing by 1,000. A US net ton is 0.90718474 t. The [company's 2018 report pp. 19, 32, 154](https://www.ussteel.com/documents/40705/43725/USS-Form-10-K-2018.pdf#page=32) and [2019 report pp. 34, 73, 157](https://www.ussteel.com/documents/40705/43725/2019%2BAnnual%2BReport%2Bon%2BForm%2B10-K.pdf/19a3251b-9ba8-02a5-3f82-389a090edf60?download=true&t=1768301289732&version=1.0#page=157) distinguish capability, realized raw steel output and operating changes. The rate limits below apply to melt, crediting a tonne of raw steel as a tonne of shippable slab even with further conversions. The last two columns are modeled headroom in tonnes, annualized only over the active periods. They are conditional on output already reported.

| US works | Nominal thousand net tons/year | 2018 output, same units | 2019 output | 2018 residual t | 2019 residual t |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gary | 7,500 | 5,958 | 4,974 | 1,398,879 | 1,578,539 |
| Great Lakes | 3,800 | 2,369 | 1,964 | 1,298,181 | 1,086,319 |
| Mon Valley | 2,900 | 2,640 | 2,331 | 235,868 | 516,188 |
| Granite City | 2,800 | 926 | 2,140 | 43,023 | 598,742 |

Initial [operating schedule](objection_supply.py) gives Granite zero before July 2018, 1.5 million net tons/year through October and 2.8 from November. Following reported idling in June 2019, reduce Gary by a quarter during July–November and Lakes by a third from July through December. Equal furnace effects and monthly boundaries are assumptions. [Restart report](https://www.aist.org/idled-u-s-steel-blast-furnace-back-in-production) and [Gary caster project](https://www.aist.org/u-s-steel-turns-to-danieli-for-slab-caster-improvement) motivate uncertainty in the operation of individual works. The more permissive Granite timing below matters. The two AK routes use the recovered answers for Middletown and Dearborn of 2.557 and 1.910 Mt capacity at 89% utilization. Holding that utilization over both years gives 281,270 and 210,100 t annually. It is a stress assumption. No additional unpriced tonnes enter from competing claims on downstream substitutes.

Annual US output must still be made. Constrain total flat-rolled output to the quarterly and cumulative [2019 Q1](https://www.sec.gov/Archives/edgar/data/1163302/000116330219000024/x2019331earningsrelease.htm), [Q2](https://www.sec.gov/Archives/edgar/data/1163302/000116330219000070/form10q190630.htm) and [Q3](https://www.sec.gov/Archives/edgar/data/1163302/000116330219000088/form10q190930.htm) tables including comparative 2018 figures. Cross-check [2018 Q2](https://www.sec.gov/Archives/edgar/data/1163302/000116330218000042/x201863010q.htm) and [Q3](https://www.sec.gov/Archives/edgar/data/1163302/000116330218000064/x201893010q.htm). The pinned transcription has Q1–3 of 2,784 / 2,841 / 2,933 and 3,075 / 2,984 / 2,783 thousand net tons. Allow ±1 thousand on each quarterly and cumulative number for rounding. This preserves the site totals exactly except in specified rounding tests. A sale already included in realized output would be double charged if also treated as incremental. These are extra-order tests, never estimates of gross shipments actually made to CSI.

## Allocation test

The [dispatcher](objection_flow.py) can sit behind any choice of actual calls. Supply a list of demands, release dates, exclusive due dates and feasible sets of works, plus piecewise output rates. Split time at every change of feasibility and capacity. Route tonnes through plant-time cells only inside their windows. Orders can split across sellers, idle periods cannot be used, and two sellers offering the same order do not create two jobs. There is no starting inventory, foreign supply, subcontracting or delayed acceptance in the base test. Unused capacity expires. Finished stock can wait after a job is released. Ignore conversion loss, transport, minimum lots and sequencing costs unless specified.

For a group of jobs B let N(B) be the union of cells they could use and D(B) their total call. The common service factor is the minimum of capacity(N(B))/D(B) over nonempty groups. This follows by the source-to-demand, demand-to-cell, cell-to-sink network. A failing trial supplies a smaller ratio through a minimum cut. A successful trial at the resulting ratio supplies an attaining flow. Values over one indicate headroom under the assumptions. This pro rata problem differs from maximizing the total with unrestricted priority.

For unknown timing of historical output b, the [quarterly solver](objection_quarters.py) optimizes over the production constraints above. For a lower endpoint minimize residual capacity separately on each distinct neighborhood, then take the smallest ratio. For the upper endpoint require **one** b meeting all cut inequalities simultaneously. The result brackets the best achievable service as historical timing varies. A separate [direct assignment LP](objection_primal.py) checks the favorable endpoints. The exploratory grid contains 95 fixed schedules. Its greatest forward check discrepancy is under 0.00002 t. The solvers' tolerances do not cover uncertainty about technical assumptions.

### How much would need to be used?

For a transparent first comparison smooth historical production proportionally over active segments. Start each call 30 days after posting with a year to finish. `Bulk` grants every domestic site of each affirmative U.S. Steel or AK objector. `Native` uses only individually matched prompt full answers and the location reading in the forms. These results relax grade assignment.

| Fixed schedule | Requests | Demand Mt | Single failures | Common service | Max served Mt if priority free |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bulk | 419 | 36.258 | 0 | 13.35% | 5.092 |
| Bulk, even empty and fully running | 419 | 36.258 | 0 | 65.93% | 24.806 |
| Bulk, shrink CSI to 2.3 Mt | 419 | 9.535 | 0 | 53.40% | 5.092 |
| Bulk, one maximum per buyer and code | 13 | 5.256 | 0 | 96.88% | 5.092 |
| Native | 268 | 30.500 | 0 | 13.07% | 4.749 |
| Native CSI and matching chemistry | 238 | 28.469 | 0 | 13.06% | 3.742 |
| Production-coded bulk denials | 85 | 3.709 | 0 | 135.99% | 3.709 |

There are 87 production denials on these codes. Two lack a route under this definition. The remaining 85 fit even at the worst quarterly timing (factor 1.1895). The residual US and AK screen excludes some legitimate alternatives. A fit remains a necessary physical check with generous conversion assumptions.

Across all quarterly timings the 238 matched CSI responses sustain **13.49–15.18%** jointly, or 3.841–4.321 Mt pro rata. Any mix up to 3.503 Mt fits the pooled routes even at adverse timing. For an arbitrary basket up to M replace a group's call by min(D(B), M) at each cut. The buyer can select different jobs and the dispatcher sees that selection. The same production schedule must work behind all of them.

Reserve the **2.3 Mt** first, with 7.235 Mt of other buyers' face quantities also competing on the 419-job network. At full modeled residual the largest pro rata fraction of others ranges from **29.86% to 47.57%** across timing choices. The result is the same at these endpoints if CSI chooses its own mix. With only 75% of residual usable it becomes 13.69–27.73% for arbitrary CSI mix. At half, even the best background schedule cannot guarantee every CSI mix. That last claim would be much stronger than the buyer selecting one feasible combination.

## Put the grade back

Read [the stated tolerances](objection_geometry.py) on `D79` and the nominal gauges in `C42`. The 251 readable responses list 8, 8.75, 9.11, 9.6 and 12 inches through 106 inches wide and 480 inches long. CSI's allowance is ±7 mm in thickness, ±15 in width. Of 238 pairs with identical chemistry, **20** asking for 215 mm (223,000 t) miss the literal nominal menu by only 0.25 mm. An 8.75-inch slab is 222.25 mm. One cannot resolve that gap with normal rounding of 8.75 to two decimal places alone. Actual gauges, a waiver or an alternative route matter.

Hold fixed a [production schedule based only on historical output](objection_witness.py). It maximizes binary utilization entropy over available tonnes by site and quarter. Use 90% of residual. For the 218 passing the gauge test, compare two layouts consistent with a pooled list of offerings. Both permit 8 inches at all named sites and 9.11 at Gary. In one allow 8.75 everywhere named. In the other restrict it to Gary. This deliberately artificial comparison predates the plant-specific challenge below.

Every full order in isolation fits both. A 2.3 Mt proportional call gives **1.5414** versus **0.9347**. In the second layout 1,676,999 t face only 1,567,555 t in their accessible cells. At least 109,443 t must move to other orders. An LP attains this shift. The reversal with single feasibility persists for usable shares from 85.49% through just under 96.28%. It demonstrates missing technical information. It does not assert those layouts were the actual equipment.

## Independent equipment and restart test

[AIST's 2021 caster directory, PDF p. 14](https://www.aist.org/AIST/aist/AIST/Publications/Directory%20Tables/2021-Continuous-Casters.pdf#page=14) lists eight relevant caster entries, with nominal 230 mm at Gary, 220 at Granite, 203 at Mon Valley and 244 at Lakes. Check the later environmental declarations, pp. 2 and 4, for [Gary](https://www.astm.org/v3/assets/blt5eb0a2cb04534832/bltb399342493a7c675/697b23e5cdff5658962753b7/1080.GW_Hot-Rolled_Steel_Coil_EPD_v3.0.pdf#page=4), [Granite](https://www.astm.org/v3/assets/blt5eb0a2cb04534832/blt132968a998fdb17e/697b23bf843e6825b22eaf5b/1072.GC_Cold_Rolled_or_Tin_Mill_Steel_Coil_EPD_v3.0.pdf#page=4) and [Mon Valley](https://www.astm.org/v3/assets/blt5eb0a2cb04534832/bltae7a9b56cf485d4e/697b23b8ebb8b400ba0453ed/1075.MV_Cold_Rolled_%26_Tin_Mill_Steel_Coil_EPD_v3.0.pdf#page=4). They describe 9, 8.75 and 8 inches and use 2021 primary data. These later sources support plausible routes but cannot certify the exact or exclusive 2018 set.

The [caster screen](objection_casters.py) puts 78 orders at Granite alone, 51 at Mon Valley alone, 102 at Gary or Granite and two at Gary alone. Five more (184,000 t) exceed the available 200 mm route's width even with tolerance. In the favorable case waive width limits and grant access to the entire corporate network. In particular use Granite's 220 mm rather than the stricter 8.75-inch figure. Do not add caster and raw steel capacities or treat the directory as a measurement of spare production.

The [contemporary presentation, slide 14](https://www.sec.gov/Archives/edgar/data/1163302/000116330218000039/a2q2018earningscallslide.htm) motivates credit for B from June 13 and A from the October 1 target instead of July 1 and November 1. Let α be the share of nameplate effective over those 18 and 31 transition days. The same assumed ramp applies to both furnaces. Actual ramp profiles are unknown. The matched 2.3 Mt proportional call needs 677,340 t on Granite alone. Its two-year residual even before restricting dates is

    641,764.854 + α × 167,269.953 tonnes.

The inequality binds. At **α = 0.212683** the LP can allocate everything under the same operation constraints. At zero, moving 35,575 t of calls to alternative requests suffices. Requiring only 90% usable raises the threshold to .662614. At 80% the proportional mix fails even at α = 1. Dropping Brazil, using only the production denials, or instead allowing a nine-inch route at Gary can remove the transition requirement. Weighting by past consumption fails even with full transition credit. These are different basket assumptions.

## First delivery changes the answer

All 269 CSI forms specify 45 shipments and 80 days to delivery. The 60 manufacturing and 40 ocean days exceed 80 if sequential. Use 80 as the stated buyer estimate and vary it. On the 238 matched orders allocate 45 equal installments from day 80 through day 365, rounding each later, with no domestic transit deduction in the base case. Make any installment after tender. The [inventory and production LP](objection_cadence.py) allows free early completion. This is 10,710 installments before pooling, 630 after merging identical windows and routes.

At full ramp the annual factor **1.1944** becomes **0.77665**. By the end of 2018 Granite-only parcels need 270,769 t, with only 210,293 t even granting the entire year's residual to them. That cut is attained. Valley-only calls also exceed 2018 residual by 5,280 t. Even a June 1 B start gives .9419. With day 56 first the factor is .6989, day 100 gives .8738 and day 106 gives .9321. Taking 20 days for domestic transit under the 80-day assumption lowers the factor to .6656. Free choice of mix restores feasibility. The smallest change from the proportional basket is 164,270 t, rising to 165,935 with width enforced.

Holding the day-80 cadence and shifting tender later, the first common posting lag that works is 57 days. At 56 the Granite gap is only 268 t. Reducing reported output by 490 net tons at Granite and offsetting it at Gary allows even 55 days. The narrow timing threshold is sensitive to rounding. Restricting the scenario to the 140 matched non-Brazil filings in the court date range permits the 2.3 Mt schedule at factor **1.0433**. The remainder of the [court test](objection-court.md) asks what the surviving orders actually identify.
