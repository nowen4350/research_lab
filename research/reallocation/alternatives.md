# Does a longer list of origins protect the buyer?

**The crude comparison favors diversification. A narrow matched comparison is inconclusive.** The difference shrinks mainly when we restrict attention to products with a close comparison. That leaves very few products. This exploratory analysis was added after scoring the [five predictions](README.md#five-predictions) and is separate from the [original historical comparison](history-plan.md).

## What counts as an alternative?

For a highly China-exposed product, take all other recorded origins with positive quantities in May–July 2024. An origin may contain many plants, or plants in several origins may have a common parent. No recorded alternative means none shipped to this market during those months. No assumption about potential entrants is needed.

The outcome is a 30% or larger decline from China **and** replacement of less than half that loss elsewhere by May–July 2025. The denominator includes every matched highly exposed line. Number of origins and volume both come from the earlier window.

| Positive outside origins | Items with the outcome | Kilograms with the outcome |
| --- | ---: | ---: |
| None | 12/25 (48.0%) | 35/72 (48.6%) |
| One | 26/55 (47.3%) | 42/105 (40.0%) |
| Two or three | 56/116 (48.3%) | 104/250 (41.6%) |
| Four to nine | 163/417 (39.1%) | 197/532 (37.0%) |
| At least ten | 544/1,399 (38.9%) | 258/799 (32.3%) |

A paper list of ten origins can include nine very small contributions. For lines with positive outside supply, compute H as the sum of squared shares of those **outside quantities** within the product. The [OECD review, note 2](https://www.oecd.org/en/publications/oecd-supply-chain-resilience-review_94e3a8ea-en/full-report/the-state-of-international-supply-chains_c5f0fe5a.html) describes using squared market shares. Our weights, exclusions and cutoff are study choices. H ≥ 1/2 means at most two equally sized origins would produce the same concentration. With no outside quantity we leave H undefined.

[OriginShares](../../proofs/ResearchLab/Economics/OriginShares.lean) shows that H ≥ 1/2 requires at least one origin with at least half the outside volume. The converse fails. Shares of 50%, 30% and 20% give H = 0.38. Grouping the last two raises H to 0.50, with no new unit of capacity. A shared upstream source could matter even more than the country count suggests.

## How comparable are these products?

Within each unit group compare concentrated lines (H ≥ 1/2) with more dispersed lines. Match within a four-digit heading and China share bands of ten percentage points starting at 25%. Include the upper endpoint in the last band. For the stricter comparison also match on the order of magnitude of total base quantity, for example 1,000 through 9,999. Give each cell the weight of its smaller side and compare its two mean event rates. Cells without both groups get zero weight.

| Comparison | NO lines, concentrated / dispersed | NO gap in points | KG lines, concentrated / dispersed | KG gap in points |
| --- | ---: | ---: | ---: | ---: |
| All with outside supply, unadjusted | 663 / 1,324 | +9.45 | 654 / 1,032 | +6.21 |
| Heading and China share | 416 / 608 | +5.22 | 275 / 286 | +3.02 |
| Same adjustment, restrict to lines with a size match | 208 / 241 | +1.20 | 122 / 122 | −0.63 |
| Same lines, also weight within size bands | 208 / 241 | +1.24 | 122 / 122 | 0.00 |

The unadjusted rates are 305/663 versus 484/1,324 for items, and 258/654 versus 343/1,032 for kg. In the last row, weighted rates are 43.87% versus 42.63% and 32.38% versus 32.38%. Deleting one heading at a time from the 74 or 58 represented headings gives a gap ranging from −1.01 to +2.65 points and −1.49 to +1.94. They measure sensitivity to the deletion of one heading.

The third row is a check added after seeing the narrow sample. It puts a limit on one interpretation. The change in products alone, with weights recalculated for the remaining heading and share cells, moved the comparison more than three points in each unit. On exactly the retained products the added size weighting changes the result by less than one point. The data cannot assign the original difference to order size, or settle whether concentration causes shortfalls for the excluded products.

## What would count as evidence of a dependable alternative?

Count independent plants with a qualified specification, documented incremental supply and a delivery date. Trace common ownership and component constraints separately. A change of origin after a tariff event is insufficient to establish either a new factory or access in a subsequent interruption. The [earlier factory test](../trade-stop/factories.md) and [sourcing evidence](../trade-stop/chains.md) illustrate why.

[Studies.Reallocation.outside_half and change_of_sample](../../proofs/Studies/Reallocation.lean) apply the concentration bound and compare the exact weighted fractions. [CheckReallocation](../../proofs/CheckReallocation.lean) reads those fractions from [the historical record](historical.json). The [calculation](origin_history.py) keeps counts and matched cells for each year. [Replay](README.md#replay) tests the classification on all 2,401 four-origin combinations with quantities zero through six, including an all-zero case.
