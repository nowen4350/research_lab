# Test actual import quantities before assuming an order

[Study](objection-supply.md) · [Court dispute](objection-court.md) · [Annual and district audit](objection-reserve.json) · [Monthly and timing results](objection-cargo.json) · [Later comparisons](objection-external.json)

## Give one buyer the whole market

California Steel Industries (CSI) describes its port of supply in the [attachment to 5348, p. 2](https://downloads.regulations.gov/BIS-2018-0006-5348/attachment_2.pdf#page=2). The [court, p. 11](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=11) describes 2018 imports from Mexico and Japan and liability for additional duties. How big could an order to replace those **recorded imports** be? Assign every compatible consumption import to this one buyer. This produces an upper bound **only for the specified recorded cells**. It says nothing about forgone trade or unexercised alternatives, and published cells can be suppressed or reclassified.

The two application numbers are 7207120050 and 7224900055. Start with the entire two calendar years 2018–19 and allow either district of entry or district of unlading to be Los Angeles (27). The [district audit](objection_harbor.py) finds **109,245 t from Japan plus 251,241 from Mexico**, in total 360,485 t before component rounding. This is only **26.26%** of the 1.373 Mt in court. Requiring entry alone gives 360,443 t. Using general imports, allowing uncertain districts or broadening to headings 7207, 7218 and 7224 changes the first comparison by under 100 t each.

The conclusion changes with the restriction. Keeping just the two codes but admitting all origins in LA gives 1.908 Mt. Admitting all US districts for Japan and Mexico gives 2.535 Mt. A route description in one application cannot restrict every purchase. A shipment recorded on another coast could arrive overland. These relaxations matter for the argument below.

| Market in the same two codes and origins | Candidate t through LA | Can every mix fit? |
| --- | ---: | --- |
| 2018 and 2019 | 360,485 | Yes under the reference production schedule |
| April 2018 through July 2019 | 189,036 | Yes even with a 9,000 t monthly merchant cap until October 2018 |
| Positive calculated duty, both full years | 77,340 | Yes even with that cap and only half the residual |
| Only months touching a forward day-80 delivery window | **23.094** | Yes with ample physical margin |

The last result really is in tonnes. In April through July 2018 the corresponding published LA quantities were 51,429, 37,865, 49,588 and 50,119 t. Most of the activity preceded the forward delivery window. A retrospective exclusion claim could still concern earlier imports. The forward restriction only makes sense for hypothetical replacements of later deliveries.

## Certifying every mix

Use the [plant calendar](objection-mills.md#independent-equipment-and-restart-test) with full transition credit, 1.3 million net tons annualized for furnace A and the [smooth historical allocation](objection_witness.py) constrained by quarterly and annual reports. Allow Japanese demand to require Granite alone or accept Gary or Granite. Mexican demand may require Mon Valley alone or accept Gary or Granite. These are restrictions inferred for this exercise from the technical routes, subject to alternative gauges and widths. They assume every called tonne is routable. They do not assume the buyer could choose the convenient route for every order.

For the first three rows require 45 equal shipments beginning on day 80. Start production on July 5 and use deadlines from June 14, the unfavorable bracket. At the full amounts check the four combinations in which each country uses exclusively one class or the other. Convex combinations of feasible flows cover every mix. A smaller total can use a subset of the flow. For the optional merchant cap, each plant-time slot also consumes a shared monthly allowance on **production** before October. Unused monthly allowance expires. Finished stock may wait. [Each flow](objection_reserve.py) checks conservation, capacity and a matching minimum cut.

- For the full 360,485 t the tight plant is Mon Valley. The Mexican class requires at least 251,241/295,522 = **85.016%** of its modeled residual. With 80% the worst mix misses by 6,436 t. Keeping all residual but imposing a 14,000 t monthly merchant cap costs up to 19,441 t. These are failures of an adverse bracket. More favorable dates can help.
- Day 56 instead of 80 or a 20-day transit deduction from day 80 still permits every mix in that first row at full residual without a merchant cap. Delaying all Granite restart credit until the next calendar month breaks the guarantee even at 100%. Allowing western districts 25–32 and uncertain locations across the three broad headings gives 532,282 t and also breaks it.

## Use actual monthly totals

[The monthly program](objection_cargo.py) includes the whole first and last month touched by a possible delivery between June 14 plus 80 days and July 5 plus 365 days. These are September 2018 through July 2019. A publication month proxies for the desired domestic delivery month. Customs and delivery dates can differ. Require no more than 80 days of advance production. Within each month intersect all possible production windows for a sufficient check and take their union for a necessary check. No production before the possible response. The date bounds can be conservative because timing errors need not be independent.

The robust dispatch assigns all Japanese tonnes to Granite and reserves the Mexican amount **twice**, once on Mon Valley and once on the Gary/Granite routes. Delete unused alternatives after actual needs are known. This is a sufficient plan for every mixture. For rejection use a necessary constraint on one genuine mix, never the extra backup alone. The capacity program can reschedule the historical output under the reported totals. A second calculation fixes the smooth profile. The LP and an independently checked flow must agree for the LP's selected profile.

| Market | Candidate t | Inner, optimized | Outer, optimized | Inner, smooth |
| --- | ---: | ---: | ---: | ---: |
| LA, two codes | 23.094 | 8,925 | 9,106 | 1,991 |
| Western or unknown, all three headings | 81,248 | 3.639 | 4.883 | 1.214 |
| National, two codes, positive duty | 484,905 | .710 | .861 | .320 |
| National, two codes, all | 1,115,510 | .423 | .546 | .206 |

Numbers are service factors, with one sufficient. The LA positive-duty subset is only 3.126 t. Western coverage under the smooth profile loses its guarantee at a 56-day lead (.725). Positive-duty national quantities under a 45-part day-80 schedule would fit even in the inner bracket with optimized production (1.152). Using their actual month totals instead, one restrictive mix fails even in the outer bracket. Eliminating the backup preserves .861. Granting all tonnes the flexible route raises the inner factor to 4.846.

## The same applications and the same import totals

Take an intentionally extreme adversary. Assign **all 484,904.944 t** from the national positive-duty comparison to one buyer. More than 346,285 t entered through district 19, Mobile. Removing Mobile leaves 138,620 t. The geographic evidence above is a strong reason to doubt the premise as a description of CSI. It is useful for a different question. Could even an analyst who knew monthly imports and annual purchases by application infer whether a domestic substitute would fit?

The [assignment exercise](objection_sequence.py) constructs one set of 31 denied requests totaling 1.373 Mt, retaining 5348, both receipt days, matched full replies, distinct technical profiles and compatible widths. It is a possible test menu. It is not identified as the litigated set. Hold all of the following fixed.

- The same filings and nominal quantities, and the same annual quantity called on **each**. Within one origin, code and route class use the same pro rata split across qualifying applications.
- Exactly the same 20 positive month × origin × code totals from the national comparison. We can split within a cell proportionally across its ports.
- The same aggregate assignment to the four route classes. In particular 100,000 Mexican alloy tonnes can use Gary or Granite, the other Mexican tonnes require Mon Valley. Only **which months draw that 100,000** changes.

Assign those flexible tonnes first, then last. The first assignment passes despite the **inner** windows, at factor **1.01648**. The second fails despite the **outer** windows, at **.86148**. The 2018 Mon Valley cut needs 273,795 t versus 235,868 t available even putting all slack at the right time. Earlier placement of 37,927 flexible tonnes is necessary and sufficient in the outer case. The corresponding inner threshold is 96,177 t. Both are checked by dispatch. The two signs survive omitting the reconstructed May 2019 values or increasing the flexible quantity to 125,000 t.

The first assignment relies on moving other production. Hold the smooth operating record fixed in both worlds and uniformly halve all calls. Put deliveries on the same day of each month, varying that day from 2 through 28. Against the **full** quantities the first assignment supports 56.40–62.38%, the second only 42.02–43.30%. The ordering therefore changes feasibility even at identical capacity and a common 50% call. The missing datum is the assignment of grade to month.

## Checking the tapes

[Annual extraction](objection_customs.py) checks consumption kg from December 2018–21 detail against the commodity records for chapters 72 and 73. There are 351,008 detail rows and 3,933 reporting code-years. The separate location calculation reads 172,360 chapter 72 detail rows on 12 tapes. It reconciles current and cumulative consumption kg, general kg, consumption value and calculated duties to the commodity table. The audits overlap.

For April 2018–July 2019, 15 direct monthly tapes are pinned in the [index](objection-inputs.json), including [April 2018](https://www.census.gov/trade/downloads/2018/Merch/im_m/IMDB1804.ZIP). The May 2019 file returned 404. Recover that month as June cumulative less June current less April cumulative on code, origin, entry and unlading districts and rate for the Japanese and Mexican semi-finished universe. All 33 cells are nonnegative and nine are active. Compare the same accounting identity across 495 directly checkable adjacent or January cells and all four measures. All match. This tests arithmetic and visible stability, without ruling out offsetting revisions. No positive consumption value with zero kg was detected in this narrow panel.

The [Census definitions](https://www.census.gov/foreign-trade/guide/sec2.html) distinguish consumption from general imports, describe suppression and warn that calculated duties are estimates. The [rate key, p. 2](https://www2.census.gov/programs-surveys/trade/technical-documentation/record-layouts/special-programs.pdf#page=2) labels provision 69 as Chapter 99. For these two codes and origins the positive-duty and 69 consumption quantities agree. This is neither a verified Section 232 payment nor a refund record. The critical missing link is an identified purchase and delivery tied to a precise specification, docket and substitute offer.
