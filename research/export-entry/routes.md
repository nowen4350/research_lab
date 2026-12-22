# When the leading partner drops, which trade links merit a look?

New exploratory comparison on [the bilateral release](../../data/collections/atlas-bilateral-v1.json). The initial US aggregates were seen. The route-level candidates will be committed by digest before evaluating their next years. Local discovery used `python -m papers search '"trade" "supplier diversification"' --scope abstract --limit 3` (same snapshots as [entry](README.md), one [arXiv lead](https://arxiv.org/abs/2601.20450)). The test uses only Atlas.

## Question and rules

A researcher can check three other countries. Does looking at the importer's purchases of related products identify alternatives that today's direct trading links miss? Compare 2010–2023 baselines for all importers across the same nine medical headings, using six-digit items and current USD. Include item-years with at least $10 million in imports, where the largest partner supplies at least 30%. Exclude self-trade and nonpositive values. Break every tie by lower partner ID. Current data can have later revisions.

Freeze three lists of up to three partners per importer, item and year. Never recommend the leading country or the importer itself. Rank by:

1. Current imports from that partner of that item.
2. Imports of the same item by the rest of the world from that partner.
3. Keep the first two direct links, then use the best remaining exporter by imports into this country of *other* items in the same four-digit heading, requiring a positive sale of the target item elsewhere. Fall back to the next direct partner. Empty slots count as zero.

Evaluate after selection. Require at least one positive import of the same item by that importer in the following year. Treat absent bilateral rows within observed item-years as zero and repeat requiring that the leader is still observed. Focus on years when imports from the original leader fall by at least half. Separately count entirely missing importer-item years. Do not select on whether total value recovered.

For each event compute positive dollar increases by other partners. Report the mean fraction of these gains covered by the three selections, giving each event one vote, and assign zero when there were no gains. Also report the fraction of events in which a selected partner gained at least one quarter of the lost dollars. Success requires both measures to improve on direct partners, and the direction of the coverage improvement to hold after excluding disappearing leaders, removing each heading and removing each year. Calculate the share of gains from previously observed partners and the share of events with total imports at least as high as before. None of these measures identifies actual substitutions, shortages, prices, physical quantities or independent manufacturers. This is a conditional retrieval test, not a prediction of which links will fall.
