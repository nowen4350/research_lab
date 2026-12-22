# What is the third slot worth?

Exploratory follow-up after seeing the [partner results](partners.md). We want to decide what data to collect. Retain the two largest direct alternatives and compare the marginal share of gains covered by one more research slot. Restrict to the same events. Use 2010–14 as initial history and score 2015–23. Select only from trading partners other than the buyer, original leader and two retained links.

- Current third direct link.
- Highest three-year purchases of this item by this importer, allowing a previously dormant link.
- Highest three-year sales of this item elsewhere in the world.
- Highest three-year purchases of sibling products by this importer, requiring sales of the item elsewhere. Fall back to the direct choice.
- A smoothed estimate of which of the four rules will capture the most. Fit on prior events with outcomes observed by the baseline date. Within each heading and rule shrink toward the global rule average by 50 events. Break policy ties in the order above. Use lower numeric IDs to resolve ties between partners.

Compare means including zero-gain events. Omit each year in turn. Count the additional gain if an oracle could choose the best of these four rules separately for every event, then if it could pick any partner. Compute what fraction of the gap beyond the best-of-four could be filled by considering *any* direct link seen in the past three years. The oracle observes future changes and provides a ceiling. The main check is whether the smoothed choice beats the direct choice in every omission. Compare opportunity from improving selection within today's information versus searching for new partners. Do not convert coverage to economic value without a tested action and utility.
