# Who competed for the original agreement?

Purchasing records preserve a distinction between selecting a supplier and ordering again from a previous selection. It changes how we read the [winner comparison](procurement.md). When offer data are missing, we can often tell which kind of agreement was used. We cannot use that category as a count of earlier offers.

## What was missing

The [vehicle protocol](channel-protocol.md) followed the [antimony case](antimony.md). We kept the earlier [pair and window rules](pairs-protocol.md). One observation is a recipient-validated award key in a product–industry pair, excluding ambiguous recipients. Each half fiscal year runs from October through March. A usable offer count is a consistently reported positive integer for that key in the pair. A vehicle is the underlying purchasing agreement. A single-award agreement may have received several offers when it was established. See [the federal definition](https://fpds.gov/help/Multiple_or_Single_Award_IDC.htm) and [instructions for orders](https://www.fpds.gov/help/Create_a_DO_TO_IDV.htm), especially Number of Offers Received. The instructions describe values populated from an agreement. We checked both fields directly in the Treasury extracts. We have no determination of which reporting or export step produces the blanks.

| Window | No usable offer count | Of these, single-award parent | Has usable count | Of these, single-award parent | Of those, more than one offer |
| --- | ---: | ---: | ---: | ---: | ---: |
| FY2026 | 1,562,887 | 1,562,885 | 208,169 | 18,331 | 2,851 |
| FY2024 | 1,606,786 | 1,606,783 | 212,080 | 19,193 | 2,642 |

**All but five** records without usable counts have a single-award parent. The code requires a nonempty parent PIID and consistent single-award flags on every included action. A missing number and an observed one are distinct. Also, many orders can repeat the same selection event.

## What the earlier winner count predicts

Among pairs with ten earlier awards, require at least five later records. Compare pairs with at most three earlier recipients against those with more, within earlier volume bins. Weight both groups by the mix of bins in the few-recipient group. The outcome is the mean fraction of later awards with an affirmative single-award parent, including unlinked records in the denominator.

| Period | Pairs, few and many | Few | Adjusted many | Gap in points | Restrict to recorded offer counts | Count vehicles once |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| FY2025→26 | 415 and 1,346 | 85.55% | 34.27% | +51.28 | +12.84 | +14.68 |
| FY2023→24 | 501 and 1,440 | 88.20% | 35.24% | +52.96 | +31.47 | +15.73 |

The missing-count majority and the positive adjusted difference passed in both periods. The two sensitivity columns reapply the five-observation rule after filtering, retaining only 74 and 43 concentrated pairs in FY2026, 99 and 60 in FY2024. When collapsing parents we keep each unlinked award as its own unit and require agreement among all children for an affirmative classification. The composition changes along with the weights. These are associations within the files. Recurring demand, contract design or specialization could all produce them.

[FY2026 results](channel.json) · [FY2024 results](channel-earlier.json) · [Procedure](contracts.py)

## How much survives removing old agreements?

We [locked this further test](renewal-protocol.md) after seeing the large difference in vehicle use. Remove previously seen award keys and orders under previously seen vehicles anywhere in the earlier eligible population. Match parent PIID and agency. Drop partial or conflicting references and count distinct later arrangements within each pair, retaining separate awards without a parent. Count all recipients on a multiple-award arrangement. First appearance in our windows may reflect the timing of a purchase under a much older agreement.

| Pairs with few earlier winners | FY2025→26 | FY2023→24 |
| --- | ---: | ---: |
| Ten or more earlier awards | 554 | 582 |
| At least ten later awards | 333 | 430 |
| At least ten after removing repeat keys | 327 | 423 |
| Also consistent references or unlinked | 327 | 423 |
| Also excluding prior vehicles | 26 | 24 |
| At least ten distinct remaining arrangements | **11** | **16** |
| Of those, still at most three recipients | **6** | **11** |

Within the remaining common bins the comparison groups have 494 and 562 pairs. The adjusted gaps for continued concentration are **51.60 and 67.08 percentage points**, clearing both directional tests but barely clearing the support rule in the first. Allowing five arrangements retains 24 and 29 concentrated pairs, with gaps of 53.10 and 44.43 points. Repeated orders explain why the original comparison was much larger. The overlap here is too thin to carry the original 90% persistence rate over to new competitions. Firm capabilities, alternative bids, delivery performance and qualified capacity remain unobserved.

## A reversal when orders repeat

A separate follow-up matched each later single-award order lacking a usable count to its parent in the same pair of annual files. We used the full two fiscal extracts for parent lookup, including modifications and rows outside October–March. We require a consistent positive integer on every observed parent action. This is a retrospective lookup. The parent may predate both files. We did **not** impute child bids.

| FY | Matched vs total parent IDs | Matched IDs with one vs several offers | Corresponding order-pair records, one vs several |
| --- | --- | --- | --- |
| 2026 | 12,661 / 14,180 | 5,855 vs 6,806 | 537,556 vs 427,458 |
| 2024 | 14,003 / 15,781 | 6,728 vs 7,275 | 390,332 vs 483,638 |

In FY2026 the matched majority changes direction just by weighting the same parents by their number of observed orders. In FY2024 multiple offers are the majority on both bases. The unknowns can reverse either result. Even a complete parent count could refer to a competition many years before the order. The next test is a comparison by solicitation cohort with a recorded first award date and actual entrants. Count once per competition across multiple related contracts.

## How many missing parents could change the answer?

This is an exploratory bound. Assign each unmatched agreement exactly one unknown binary label shared by all its observed records. In FY2026, 1,519 unresolved agreements cover 597,871 observations. A strict majority with **one** offer would need 1,236 more agreements if counting each once, or 243,887 more order records if weighting by orders.

[BundledCounts.exchange, possible, forced and majority](../../proofs/ResearchLab/Economics/BundledCounts.lean) give an exact calculation. To maximize weight at a fixed number of one-offer labels, give them to the most frequent unmatched parents. To minimize, use the least frequent. Swapping tied weights changes nothing. No missing-at-random premise is required.

| FY | Orders to cross | Smallest number that can suffice | Number that always suffices | Count needed for a majority of agreements |
| --- | ---: | ---: | ---: | ---: |
| 2026 | 243,887 | 17 | 1,480 | 1,236 |
| 2024 | 413,060 | 68 | 1,740 | 1,163 |

In FY2026 the largest 16 account for 242,602 and the largest 17 for 249,279. The smallest 1,479 cover 242,944 and the smallest 1,480 cover 246,230. [Vehicles.directions, both, recent_targets, few, enough and witnesses](../../proofs/Studies/Vehicles.lean) check the matched directions, majority arithmetic and crossing implications using those sorted totals. [CheckContinuity](../../proofs/CheckContinuity.lean) checks the aggregate constants. [The replay](contracts.py) checks the empirical ordering and weights, including both adjacent sums. These are bounds on attribution within a selected set of records. They say nothing about equivalence between a buyer's specifications or deliveries.

[Later results](renewal.json) · [Earlier results](renewal-earlier.json) · [Moving from sellers to qualified capacity](backups.md)
