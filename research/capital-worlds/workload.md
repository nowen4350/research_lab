# Can the surviving providers serve the load?

**For a frozen sample of Chinese-family models, 99.38% of measured requests have another ordinary offer outside US headquarters. At twice each survivor's original load, only 53.92% fit.** Both figures allow any price. The first measures access to some offer, the second the maximum number of equal-cost requests that can use those offers at once. Neither estimates the physical capacity of a country.

[Study](hosts.md) · [Plan](workload-plan.md) · [Second window](transfer.md) · [Load results](host-load.json) · [Contract limits](host-capacity.json) · [Checks](hosts.md#checks)

## What the counter counts

Each model page exposes an endpoint statistics table for its version. We match the standard variant by exact provider name and tag. The first window contains 807 distinct IDs. On all 787 rows with statistics, the request count equals the latency request count. Treat the unit as a **latency sample**, without assuming complete coverage of traffic, tokens, output value, successful execution, unique users or hardware time. No first-window counts are zero among the 657 observed ordinary rows. Seven ordinary rows lack counts. The computation uses only observed counts as weights, while keeping the possible offers.

The 787 rows include 697 with both count and speed on 30-minute windows and 90 with a day-long speed window. All 664 ordinary offers link to a row, 588 have eligible speed. Of 152 affordable routes, 151 have counts and 140 have a 30-minute median speed. Of 14,240,126 counts visible across the pages, 13,025,492 match ordinary offers and 4,020,230 match affordable ones. In the latter comparison 71.8% of all page counts fall outside the screen. The first API prices and uptime were collected **before** the pages. The speed supplement joins nearby measurements.

### Headquarters and region

| First sample | Counts | US headquarters | US-looking region | No US or EU classification |
|---|---:|---:|---:|---:|
| C, all ordinary | 11,589,556 | 7,868,125 | 3,299,316 | 8,227,254 |
| C, within 25% | 3,505,613 | 1,720,798 | 709,302 | 2,793,748 |
| U, all ordinary | 1,435,936 | 1,318,217 | 415,961 | 1,019,165 |
| U, within 25% | 514,617 | 514,515 | 165,267 | 349,350 |

Four labels are kept distinct. The model family names a developer, headquarters names a provider, the provider directory may list several countries for its data centers, and an endpoint may display a region string. We count `us`, `us-...` and `eastus...` strings as US-looking and `eu` or `eu-...` as EU-looking. Explicit, global and absent fields are recorded separately in the source. No row has a nonempty declared region. These strings need not identify all underlying machines.

Among C ordinary counts, US headquarters account for 67.89%, while only 28.47% carry a US-looking region. Even if the reported US and EU strings were exact, assigning the unresolved 70.99% either way would permit a US share from 28.47 to 99.46%. The headquarters model therefore cannot answer a physical shutdown question. Unknown headquarters account for 68,350 further counts. They are ineligible for either exclusion and should never be added to named US traffic. On the affordable C slice, US headquarters account for 49.09%. The affordable share reflects a different population.

## Locked first calls

The [plan](workload-plan.md) excludes the single pilot version. The denominator here is 3,013,149 counts on affordable C routes over 65 occupied versions. One of three calls holds.

| Prediction | First comparison | Result |
|---|---|---|
| Over half at US headquarters | 1,228,334 or 40.8% | Miss |
| The fraction of activity with no outside offer is below the fraction of occupied versions stranded | 728,417 / 3,013,149 versus 32 / 65 | Hit |
| At twice the remaining load, less than 75% of positively reachable demand fits | 2,127,363 / 2,284,732 or 93.1% | Miss |

For that last test the denominator excludes versions that have no surviving provider with positive original capacity. Counting the entire sample would have given 70.6%. Using that denominator to score this call would turn a miss into a hit. The pilot version's inclusion raises the US share materially.

## Remove a provider group

Use all original ordinary counts and the original list of possible routes. Replace the marketing claim of access with a flow calculation. Each model sends whole requests only to its listed surviving providers, splitting them if useful. Capacity is a multiple of the supplier's old counts for this portfolio, fungible across its versions. A route that individually had no measured traffic can use other capacity at that provider. No time is charged for moving a job. These choices favor reassignment. Conversely an idle provider gets no capacity credit. Losing access here means all offers from the specified headquarters and unknown headquarters disappear.

| Basket and exclusion | Original demand | Retained at existing suppliers | Can reach a positive supplier | Fits at double |
|---|---:|---:|---:|---:|
| C, US | 11,589,556 | 3,653,081 | 11,517,268 | 6,248,670 |
| C, China and Singapore | 11,589,556 | 9,143,920 | 11,579,599 | 11,579,599 |
| U, US | 1,435,936 | 117,719 | 1,180,672 | 235,438 |
| U, China and Singapore | 1,435,936 | 1,435,533 | 1,435,936 | 1,435,936 |
| Combined, US | 13,025,492 | 3,770,800 | 12,697,940 | 6,484,108 |
| Combined, China and Singapore | 13,025,492 | 10,579,453 | 13,015,535 | 13,015,535 |

The U basket loses a larger **fraction** under the US exclusion, while the much larger C sample loses more counted requests. The combined exercise shares suppliers across both. It does not include their other models or private customers. Removing mainland headquarters alone allows all measured ordinary C activity at twice the surviving counts.

## Hold demand fixed while changing the price

Keep every original ordinary C request assigned to its original price bracket. We know the quote for the standard 4,000/1,000 token basket, not the price each user paid. Admit another ordinary provider for that model if its quote is within the stated multiple of the **original provider's** quote. This controls for changing the demand sample in the cheap-route exercise.

| Excluding US headquarters | Any permitted offer | Served at twice the load |
|---|---:|---:|
| No increase | 9,273,324 | 5,503,477 |
| At most 25% more | 10,285,345 | 5,580,864 |
| At most double | 10,974,539 | 6,248,670 |
| No price cap | 11,517,268 | 6,248,670 |
| No version or price restriction, one common pool | 11,589,556 | 7,306,162 |

At a 25% premium ceiling, 90% coverage would require 10,430,601. Even infinite capacity misses by **145,256**. Relaxing the ceiling beyond double restores some choices and no additional volume at twice the load. At unlimited price, disallowing reassignment of incumbent jobs reduces 6,248,670 to 6,244,938. Dedicating capacity to each version at each provider reduces it to 6,209,177. Removing each developer family in turn, rebuilding demand and supply, puts the unrestricted doubled share between 49.57 and 56.38%.

## A bound a buyer can audit

At unlimited price, 59 C versions with 10,432,002 counts can access just 17 surviving providers with 2,545,558 original counts. Some of the 59 have no offer. Let g be a common multiple. Even if every other request were served, the whole basket could receive at most

    11,589,556 − 10,432,002 + 2,545,558 g.

At g = 2 the bound is attained. Even doubling equipment and granting another 80% efficiency per machine falls short of 90% **if** these multipliers convert one-for-one to common capacity. The inequality gives a necessary factor 9,273,047 / 2,545,558. With capacity rounded down at each provider, the first factor in steps of 0.0001 attaining the target is **3.6429**. The preceding factor serves 10,430,504, the next 10,430,759. With China and Singapore removed instead, the minimum is **1.1408**, from 10,430,321 to 10,431,235.

A different investment rule can do better. Suppose new service can be bought at any eligible vendor in exactly the required quantities. Keep all 3,653,081 incumbents. Adding one slot per further order takes exactly 6,777,520 extra slots to reach 90%, or 2.8553 times initial supply **in total**. At least that many are needed by conservation. There are enough remaining orders with some offer to assign the new slots. A vendor unable to obtain equipment breaks this construction.

The [flow engine](host_load.py) verifies each schedule independently against a matching cut. To find full coverage of just the reachable subset, it starts at zero, solves a scaled integer flow, raises the multiplier to the necessary ratio on a violated subset, and repeats. Each violated ratio strictly increases, and there are finitely many. A feasible flow at the final ratio certifies the divisible minimum. For C outside US headquarters this is 10,359,714 / 2,545,558, about 4.07, set by 43 versions. [The price comparison](host_capacity.py) instead searches an integer grid for the lower target, 90% of the original population.

## What is proved

[RouteLoads](../../proofs/Studies/RouteLoads.lean) proves the accounting implications of the supplied cut, the speed hurdle, first-call arithmetic and directed expansion in `cut`, `first`, `minimum`, `faster`, `adjacent`, `flexible` and `directed`. [The reader](../../proofs/CheckHostPanels.lean) checks ten load rows and four contract cases. The endpoints, counter interpretation and weighted primal and dual certificates are checked by private replay. [Small flow tests](test_host_load.py) enumerate 1,296 networks and compare all cuts. Only the separate [unweighted analysis](host-slots.md) verifies complete schedules and incidence in Lean. Check [the future window](transfer.md) before treating measured activity as any kind of limit.
