# Does losing the only listed large seamless route predict later decisions?

A new, narrower exercise after the [two objection games](objection-reversal-protocol.md). This tests a different prediction about **Commerce's disposition**. The objection games stop in 2020. Do not inspect, decode, train on or test **any** objection field on a 2021 arrival. No search for test decisions or later judicial accounts of this product before scoring.

## Discovery, already seen

I inspected portal activity and both status snapshots through 2020. In 7304390072 and 7304390080, sole U.S. Steel marks went from 135 denials out of 135 requests received in Q1 2020 to 97/167 in Q2, 0/144 in Q3 and 48/173 in Q4. One buyer dominates. Across the large diameters below I know the pre-period split, including a Q4 rebound, plus the 2018 Lorain site pattern. I have seen 2021 company accounts, later operating evidence including continuing idling, the archive vintages, non-tube court cases and the held menu's HTS counts (14,477 at 7304 in February–June 2021). I have not inspected 2021 tube decision labels. Selection after discovery favors a strong story. These are retrospective tests. The aim is to find out whether the pattern travels at all.

## Population and timing

Use the same sealed portal CSV. Fit on its first arrival through September 30, 2020, including only GRANTED or DENIED in `01/19 status`. The [provider's page](https://www.quantgov.org/tariffs) suggests January 19, 2021, with inconsistent year references. Do not treat this as verified real-time data. Score DENIED vs GRANTED on `11/09 status` for requests received February 1 through June 30, 2021. Predict every request before restricting to these statuses. Account for unresolved, missing and withdrawn separately. Freeze once. No outcome or opposition refresh and no conditioning on held protests. Use only request fields from the held menu. Commit this design, then code and a digest of every held probability before looking at the scores.

Use three families of circular seamless pipe and tubing. Codes, with leading digits included, are

- 73043900 ending in 36,40,44 (small), 48,52,56 (straddling), 62,68,72,76,80 (large)
- 73045980 ending in 30,35,40 (small), 45,50,55 (straddling), 60,65,70,80 (large)
- 730419 ending in 1030 (small), 1045,1060,5050 (straddling), 1080,5080 (large).

All large codes start above Fairfield's 9.875 inch maximum per the [2019 company report](https://www.sec.gov/Archives/edgar/data/1163302/000116330220000012/form10k191231.htm) and the Census concordance. The large classes need not all fit Lorain, and the small classes need not be supplied at Fairfield. Treat the middle group as ambiguous. The April 2020 indefinite idling of Lorain, which offered larger diameters, was public before the test. Do not use actual post-forecast production or capacity as features.

## A loss of pivotal supply

Let S indicate U.S. Steel as sole distinct recorded name, D denote denial. Estimate Pr(S), Pr(S,D), Pr(not S,D) jointly by smoothed frequencies. With no adjustment predict the sum of the latter two. If Commerce needs an available source to deny, the firm could still file but its intervention becomes less likely to suffice. For large classes only, replace the S denial component by 0.1 Pr(S) in the main stress. Allow one in ten denials on residual grounds including inventories, restart or flawed application. This is a behavioral assumption informed by 2020, not an identified parameter. Include 0, 0.25, 0.5 and 1 instead of 0.1, and the same rule without the diameter restriction. Also learn a pooled large S denial probability from July–September, adding one success and one failure. No change to other marks. This reduced game leaves the historical probability of S fixed. The observed denial rate alone cannot distinguish changes in entry from changes in the payoff to filing.

Use the same hierarchical empirical rates throughout. Start with all training cells for these codes plus one observation per joint category. Update at family, ten digits, buyer by ten digits and buyer by ten digits by any-China flag, in that order. Add 20 pseudo-cases at each step distributed per the parent. Compare the full unadjusted hierarchy, family only, ten digits, post-April (April–September), Q3 only, a 90-day half-life ending at October 1, and a hierarchy also splitting at the end by exact origin tuple and by a nearest power-of-two quantity bin (tonnes, rounded down with floor one). Include Q3 and post-April versions of this last control. Clip all probabilities to [0.001,0.999].

## Challenge

Compare paired binary log losses in nats per resolved **large** request. A useful restriction requires the 0.1 intervention to improve by at least 0.01 over both the ordinary hierarchy and the Q3 hierarchy, beat each other unmodified statistical control, and retain strictly positive gains over those two main comparators after deleting any one buyer, family or arrival month. Otherwise it fails. Show volumes, prediction calibration, time splits, adverse attrition, equal-buyer and clustered uncertainty, non-China and any-China cuts, and effects of applying the rule to smaller diameters. No rescue via subgroups. Neither a win nor a loss can establish the factual content of the unobserved 2021 objections, tons delivered or the cause of the 2020 break.
