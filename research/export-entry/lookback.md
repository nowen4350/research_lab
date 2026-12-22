# What is the third slot worth?

Exploratory follow-up after seeing the [partner results](partners.md). We want to decide what data to collect. Retain the two largest direct alternatives and compare the marginal share of gains covered by one more research slot. Restrict to the same events. Use 2010–14 as initial history and score 2015–23. Select only from trading partners other than the buyer, original leader and two retained links.

- Current third direct link.
- Highest three-year purchases of this item by this importer, allowing a previously dormant link.
- Highest three-year sales of this item elsewhere in the world.
- Highest three-year purchases of sibling products by this importer, requiring sales of the item elsewhere. Fall back to the direct choice.
- A smoothed estimate of which of the four rules will capture the most. Fit on prior events with outcomes observed by the baseline date. Within each heading and rule shrink toward the global rule average by 50 events. Break policy ties in the order above. Use lower numeric IDs to resolve ties between partners.

Compare means including zero-gain events. Omit each year in turn. Count the additional gain if an oracle could choose the best of these four rules separately for every event, then if it could pick any partner. Compute what fraction of the gap beyond the best-of-four could be filled by considering *any* direct link seen in the past three years. The oracle observes future changes and provides a ceiling. The main check is whether the smoothed choice beats the direct choice in every omission. Compare opportunity from improving selection within today's information versus searching for new partners. Do not convert coverage to economic value without a tested action and utility.

## Results

**Look farther back before widening the search.** On 1,978 events in 2015–23, the two retained partners captured 25.74% of other partners' gains on average. One more research slot added the following percentage points. Each event has equal weight, including those without any gain.

| Third choice | Extra percentage points |
| --- | ---: |
| Direct, latest year | 9.59 |
| Direct, three years | **11.16** |
| Three-year sales elsewhere | 8.44 |
| Three-year related products with fallback | 7.53 |
| Smoothed choice among four rules | 10.57 |
| Best of four in hindsight | 20.17 |
| Best of four or any prior three-year direct partner, in hindsight | 38.00 |
| Any other partner, in hindsight | 39.74 |

The smoothed choice beat current-only in each annual omission by 0.65–1.34 points. Simply using the three-year direct choice beat current-only by 1.24–1.98 points across the same omissions. These overlapping checks cannot establish uncertainty for a new market. The [consumer comparison](consumer-results.md) asks whether the simpler rule transfers.

Expanding the candidate set to include any recent direct link accounts for 91.1% of the possible gain beyond choosing perfectly among the four rules. This is an upper bound on opportunity from reranking known relationships. A practical ranker still has to distinguish them before seeing outcomes. Perfect selection is unattainable here, and extra coverage alone says nothing about the economic benefit of acting.

## Replay

With the [same bilateral cache](partners.md#replay), run `python research/export-entry/lookback.py | diff - research/export-entry/lookback.json`. The script checks the original market lock and aggregate results before adding the 2008–09 history. In [the output](lookback.json), the all row contains mean fractions. Each year label omits that year. The [query](lookback.sql) counts previously dormant partners, assigns zero to an empty choice and uses earlier completed outcomes only for the smoothed comparison.
