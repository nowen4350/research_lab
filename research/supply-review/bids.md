# Which 100 buying markets should get a competition review?

**For recurring purchases, start with bids. For repeating orders under old agreements, look up the competition that established the agreement.** A rule built on earlier bidding identified 53 later cases in 100 reviews. The fewest-winners rule identified none on this measure. Its cases almost never returned as standalone purchases. They still deserve a different check.

[Study guide](README.md) · [First protocol](protocol.md) · [Fixed budget protocol](budget-protocol.md) · [Test 1](offer-results.json) · [Test 2](budget-results.json)

## What counts as a lead

One review costs one slot. A market here is one four-digit numeric Product Service Code paired with one six-digit manufacturing industry. Require ten positive award keys in the previous year. A later hit needs **at least five known new standalone selections, with strictly more than half reporting one offer**. This counts reported selections. It omits unsuccessful and cancelled requests. Neither technical eligibility nor interruptions are outcomes.

Use Defense agency 097. Count positive base actions on purchase orders or definitive contracts (B or D) with no parent agreement. Collapse identical office and solicitation IDs, and exclude conflicting classifications, invalid recipients, ambiguous award keys and prior-year identifiers. A missing, conflicting or nonpositive offer count remains unknown. Keep only April through September by first eligible date. Refer to the [selection](build.sql) and [later-window rules](later.sql) for exact exclusions.

## The fixed budget

The test went **back in time** after an initial FY2026 comparison exposed a coverage problem. The lab had already examined earlier fiscal first halves. We committed a [protocol](budget-protocol.md) and [digest](budget-lock.json) of four lists from 2,951 FY2022 markets before extracting the April–September FY2023 outcomes. These are revised December 2026 files. Market overlap, later corrections and the choice of test after an earlier result limit claims about future use.

| How the 100 were chosen in FY2022 | Absent | Returned with fewer than five known | Scorable | Hits | Hits omitting September |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fewest winners, then most awards | 98 | 2 | 0 | 0 | 0 |
| Most known standalone selections | 3 | 0 | 97 | 5 | 5 |
| Highest one-offer share with at least five known | 19 | 36 | 45 | 31 | 25 |
| Highest (one-offer count + 2) / (known + 4) with at least 20 known | 8 | 4 | 88 | **53** | **54** |

The last rule cleared both thresholds. It beat the better of volume and winner count by 48 hits against a requirement of ten, and the raw fraction by 22 against a requirement of five. Reclassifying all missing counts as single or multiple offers left all four hit totals unchanged. The lists overlap. Thirteen of the 100 in the last list also appear on the raw-fraction list.

**Coverage explains the result against the raw fraction.** Among scorable cases the raw fraction actually found 31/45 (69%) versus 53/88 (60%). It spent 55 slots on cases with insufficient later data. The comparison changes both the history minimum and the smoothing at once. It cannot attribute the improvement to smoothing. Both are research choices. Unequal review costs, high losses on rare products or a different outcome could change the preferred rule.

| Outcome year | Fewest winners | Volume | Raw fraction | Repeat bidding | Repeat without September |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2023, registered transfer | 0 | 5 | 31 | 53 | 54 |
| 2024, descriptive | 0 | 8 | 37 | 61 | 53 |
| 2025, descriptive | 0 | 7 | 37 | 69 | 67 |
| 2026, descriptive | 0 | 8 | 26 | 63 | 64 |

Every cell is hits per 100 earlier choices. September 2026 has only 2,779 included selections, after 17,955 in August. The December file can still be incomplete. No cross-year independence or representative sampling assumption enters these totals. The same buyers and goods can recur. The registered comparisons concern these files only.

## Why we changed the test

In the [initial experiment](protocol.md), train on FY2024 → FY2025. [Lock](offer-lock.json) 2,729 forecasts from FY2025 before scoring FY2026. Only 962 markets in 208 industries had at least five later known selections, covering 107,054 known and five unknown counts. Compare the highest 192 **among those 962**. Equal weight per market. The outcome here is a fraction, different from the hit definition above.

| Inputs | Mean one-offer fraction among selected | Brier score across all 962 | Scorable in an earlier-only list of 545 |
| --- | ---: | ---: | ---: |
| Recipients and volume | 32.01% | 0.223359 | 6 |
| Add bidding history | 54.75% | **0.203794** | 174 |
| Add purchasing relationships and size | 55.42% | 0.203894 | 179 |
| Add historical material uses, words and import concentration | 55.61% | 0.203893 | 178 |

The all-market mean was 33.64%. The purchasing model beat count by 23.41 percentage points and reduced error. Omitting one industry at a time left a 21.65–23.79 point improvement. That sensitivity range is not a confidence interval. Most of the improvement was already present in bidding history. The material increment **failed** its one-point target at 0.19 points, with 178 of 192 selections unchanged. In FY2025 all 1,433 pairs with a matched historical use had a majority-origin line somewhere in the mapping. That feature could barely distinguish materials.

The earlier-only purchasing list lost 366 of 545. Allowing their unknown outcomes to be anywhere in [0,1] gave a mean of 18.36–85.51%. Selecting on future coverage overstates what a buyer could know. This motivated the second protocol. Both tests, including the disappointing material increment, remain in Git.

## What would change the decision

A separate [question about expiring contracts](../../frontier/questions.md#capacity-competition) still needs expiring agreements, unsuccessful requests, dated owners and actual replacement competitions. For a prospective repetition, freeze the new lists at the time of review, keep a sample outside the lists and record actual staff hours. Independently obtain the qualified production sites and accepted quantities before treating a one-offer pattern as a supply problem.

[Replay](README.md#replay) runs both comparisons. The original [forecast code](offer_models.py) and [fixed queues](budget.py) retain tie-breaking, missing-count sensitivities and rejected tests. The review rules do not estimate a probability of defense shortfall.
