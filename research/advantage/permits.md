# Did automated permitting favor large installers?

[Study guide](README.md) · [Frozen protocol](protocol.md) · [Training digest](lock.json) · [Results including both vintages](pilot.json)

**Only one of three predictions passed. Its magnitude depends heavily on how cities are weighted.** The ten largest licenses outside each county gained 9.78 percentage points relative to local peers in an equal-city comparison. The smallest pilot drove the result. That city had the least room to shorten review. A causal interpretation is especially weak.

## What changed

SolarAPP+ automated parts of residential solar plan review. The [NREL pilot report, Tables 2 and 3](https://docs.nlr.gov/docs/fy22osti/81603.pdf#page=16) identifies invited development partners and high-volume firms. The three California starts were Pleasant Hill on 3 November 2020, Menifee on 4 May 2021 and Stockton on 1 July 2021. [Table 5](https://docs.nlr.gov/docs/fy22osti/81603.pdf#page=20) covers 18, 26 and 48 SolarAPP+ submissions in those pilots, with 10, 18 and 32 inspections passed by the respective data cutoffs. These small, selected counts cannot be joined to the utility rows.

**The mechanism predicts least help from faster review in Pleasant Hill.** Traditional reviews there already averaged less than a day. NREL reports the smallest time improvement there. Yet the largest relative gain appears there. The same report's footnote 12 gives average contractor hours of 1.94 for controls and 2.05 with the tool. See [page 21](https://docs.nlr.gov/docs/fy22osti/81603.pdf#page=21). [Page 28](https://docs.nlr.gov/docs/fy22osti/81603.pdf#page=28) also distinguishes Pleasant Hill's stand-alone implementation from integration in the other two cities. Time saved by a public office need not free a crew to install more panels. Other channels, including process predictability and invitation effects, remain open.

## Test and denominators

This is a retrospective market prediction. [Commit `e0e70b4`](https://github.com/nowen4350/research_lab/commit/e0e70b4dc021e9875d3be8f2ca0bf3b9aee724b6) froze the [rule](pilot_screen.py), comparison, three predictions and digest of license portfolios before fetching the outcome and revision archives. The [plan](protocol.md#test-before-scoring) discloses prior reading and the timing issue with the baseline file's footer. Only this component had a forecast lock.

Use [California DGStats](https://www.californiadgstats.ca.gov/archives/interconnection_rule21_applications/), PG&E and SCE, and [field definitions](https://www.californiadgstats.ca.gov/get_file/interconnected_applications_key/) B12, B14, B16, B28 and B36 on the application key. The service city can differ from the permitting authority. Approval is permission to operate. Count small residential, apparently new, non-self-installed PV without storage up to 10 kW DC. Keep records later inactive. Classify licenses by training watts in October 2017 through September 2018. Use the two nearest qualifying places by training volume ratio within county and utility, with [named exclusions](https://docs.nlr.gov/docs/fy23osti/85827.pdf#page=14). Do not infer parent companies, installed capital owned by installers or project eligibility.

| File | Raw PG&E and SCE rows | Eligible across both utilities | In nine city ranges | Launch rows dropped |
| --- | ---: | ---: | ---: | ---: |
| August 2020 training source | 898,781 | 755,731 | Training window only | — |
| December 2022 primary | 1,329,291 | 1,042,032 | 23,487 | 582 |
| December 2025 revision | 1,871,476 | 1,312,465 | 23,729 | 580 |

The city ranges include months −24 through +15, with zero removed from all calculations. The four windows are −24 to −13, −12 to −1, +1 to +12 and +4 to +15. The last two overlap. The principal pilot comparison uses **3,621 → 4,447 approvals and 18.148 → 23.224 MW**. It mixes older permits still in progress with later decisions. The training period is separate.

## Frozen decisions

Each leader group is fixed before the pilot. L is the top five licenses locally. X is the top ten outside the county across the two utilities. Measure the change in share of approved watts, then subtract the equal mean change in the two peers using their own baseline groups. M is the local forecast's total variation error less the error of a half local, half outside mixture. Unknowns are a bucket and remain in every denominator. An unseen license gets zero predicted share.

| Pilot | L points | X points | M improvement | Local error | Outside error | Mixture error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pleasant Hill | +8.82 | +30.73 | −0.34 | 56.24 | 63.34 | 56.59 |
| Menifee | −2.71 | +3.45 | +0.89 | 65.02 | 73.79 | 64.13 |
| Stockton | −6.96 | −4.84 | −3.34 | 57.16 | 68.25 | 60.50 |
| Equal mean | **−0.28** | **+9.78** | **−0.93** | | | |

The mean **and** at least two cities must strictly beat zero for L and X, one point for M. Exact fractions decide. Only X clears both conditions. The mixture improves one city by less than a point and has larger errors on average. These are correlated descriptive checks with three pilots and deliberately selected installers. The hit count has no probability interpretation.

## Predeclared challenges

The first two columns after own change subtract each peer separately, in the order below. Earlier uses the two twelve-month blocks before launch. Adjusted subtracts that earlier contrast from the main one. Count weights each application equally within a city. Lag starts the later window three months later.

| Pilot | Group | Own | First | Second | Main | Earlier | Adjusted | Count | Lag |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PLEASANT HILL | L | 13.90 | 17.62 | 0.03 | 8.82 | −6.39 | 15.21 | 8.35 | −4.43 |
| PLEASANT HILL | X | 17.62 | 16.09 | 45.37 | 30.73 | −2.07 | 32.80 | 29.23 | 28.99 |
| MENIFEE | L | −17.58 | −14.57 | 9.14 | −2.71 | 1.93 | −4.64 | −8.59 | −2.84 |
| MENIFEE | X | −5.05 | −8.08 | 14.98 | 3.45 | 0.55 | 2.90 | 4.79 | 7.20 |
| STOCKTON | L | 5.78 | −4.11 | −9.81 | −6.96 | −0.63 | −6.33 | −8.71 | −9.60 |
| STOCKTON | X | 5.18 | −6.08 | −3.60 | −4.84 | −12.13 | 7.30 | −6.45 | −5.52 |

Menifee's X licenses actually lost share. Their decline was smaller than the average of the two peers. Stockton's gained share but lagged both peers. The X mean remains positive with application counts (+9.19), lag (+10.22) and adjustment (+14.33). Stockton's earlier gap of −12.13 points explains its change of sign after adjustment. The earlier gaps make parallel trends doubtful.

| City in match order | Approvals | DC watts | Shared L and X licenses | Unlinked watts |
| --- | ---: | ---: | ---: | ---: |
| PLEASANT HILL | 168 → 172 | 893533 → 1062330 | 2 | 0 → 0 |
| LAFAYETTE | 137 → 111 | 839743 → 725909 | 2 | 0 → 0 |
| BYRON | 42 → 12 | 284655 → 92500 | 3 | 0 → 0 |
| MENIFEE | 1541 → 2069 | 6855104 → 9823655 | 3 | 0 → 0 |
| TEMECULA | 671 → 1075 | 3836653 → 6058545 | 3 | 0 → 0 |
| LAKE ELSINORE | 669 → 747 | 3201515 → 4413288 | 4 | 0 → 0 |
| STOCKTON | 1912 → 2206 | 10399089 → 12337691 | 4 | 0 → 3520 |
| MANTECA | 989 → 1293 | 5066716 → 6421705 | 4 | 0 → 0 |
| LATHROP | 241 → 367 | 1147172 → 1690685 | 4 | 0 → 0 |

[The aggregate record](pilot.json) includes each period's L, X, intersection and unknown totals, errors for all nine places, and post-period watts from valid licenses absent locally in training. Table entries use primary data in the two main windows. The [source notes](https://www.californiadgstats.ca.gov/get_file/interconnected_applications_readme/) explain the June 2020 integration of data series.

## What changes after scoring

These are exploratory checks. The original verdict stands.

- Pleasant Hill supplied 4.92% of pilot watts before launch. Weight the three within-city contrasts by those prior totals, keeping the peer averages fixed, and X becomes **+0.04643 points**. Omit Pleasant Hill and average the remaining two equally to get **−0.69141**. Pooling all pilot watts separately each year gives a change of +2.72 versus +1.37 for pooled peers. These answer different questions because market composition also moves.
- Overlap matters. Licenses belonging to **both** groups account for +9.05 of the +9.78 equal-weight points. The X-only contribution is about +0.73. Under prior-watt weighting, the shared contribution is +1.10 while the total is +0.05. A positive X test provides little support for an advantage unique to outsiders. A contractor large outside the county may already work locally.
- Hold one peer per pilot. Across the eight possible triples every mean is positive, from +0.65 to +18.92. Only four pass the two-city rule. Byron falls from 42 to 12 approvals. Treating every unlinked watt adversarially leaves the X mean between +9.78 and +9.80 points after outward rounding.
- The revised file uses two parts per utility and the labels `Photovoltaic` or `Photovoltaic, External Inverter` for the new encoding. [Parsing rules](pilot_panel.py) keep the training lock fixed. The two extracts share 23,429 eligible application keys within the ranges, with 58 primary-only, 300 revision-only and one changed watt value. Among common keys there are no changes in city, approval month or normalized license. The new equal means are L +0.09, X +9.71 and M −0.87. The L mean flips but still fails in two cities. Prior-watt X is +0.39. The revision is not an independent sample.

## Checks and next test

The [second reader](audit_inputs.py) uses DuckDB and [separate SQL](approval.sql) to rebuild leader groups and 144 portfolios, counting four windows, nine places, two weights and two vintages. Initial fixed precision of ten decimal places admitted 264 extra training-source rows. In the primary outcome 252 excluded sizes also began with `10.0000`. The committed SQL retains 24 decimal places and matches the frozen Decimal reader, which tests the cutoff **before** rounding to a watt. The scoring rule never changed.

[PermitPilot](../../proofs/Studies/PermitPilot.lean) proves `primary`, `pre_watts` and `mixed` using exact rational shares for X in the original vintage. [Lean's input check](../../proofs/CheckAdvantage.lean) reads all 36 underlying sums. The [replay](README.md#replay) rebuilds the private forecast errors and [sensitivity checks](sensitivity.py). The M decision cannot be reconstructed in full from public portfolio sums alone.

A stronger design would enroll matched authorities before rollout, lock both city and volume weights, document assignment and use, link actual permits through completion, and measure staff and installer time separately. Include denied applications, contemporaneous policy changes and untreated locations. This test supplies no estimate of a general AI effect or a national advantage.
