# Before reading the robot customs quantities

27 December 2026 UTC. Historical check of judgments recorded before lab extraction. Data already public. I have seen the installation and density releases, China’s output in sets, descriptions of US import reliance, a news claim that China became a net exporter and [a research group’s customs summary, pp. 1–6](https://delab.uibe.edu.cn/docs/2026-01/7cc54c4de7f648bf9e3c720469268314.pdf#page=2) by **value**, including Japan’s 67.2% share of Chinese imports across a broader basket. I have not consulted the Comtrade physical quantities for these tests. This is no blind test of the background claims.

## Choices

Use the annual [UN Comtrade preview](https://comtradeapi.un.org/) for goods, 2025, reporters mainland China 156, US 842 and Japan 392. Use separate inquiries for imports M and exports X for the two HS 2022 headings explicitly labelled industrial robots, 842870 and 847950, all first partners, second partner world, aggregate modes and customs. Pool across the two **subheadings**. This deliberately excludes many specialized welding, spray and semiconductor handling machines. No conversion between an imported item, an installed industrial robot and a set at a factory. Count equipment trade at borders, including re-exports.

The budget is 12 annual queries for 2025. Reject truncated, duplicate-partner or mislabelled responses. For each side of a primary comparison require both subheadings with the exact partner or world rows, finite nonnegative measures and an explicit false estimation flag for that measure. Require positive denominators. Use net kg (`netWgt`) and for the count question only supplementary items (`qty`, unit 5 and whole). Treat an absent row or unusable input as open. Do not infer shares from dollars, replace missing partners with zero, change threshold or swap to a different quantity field.

## Seven predictions

1. China exports more items than it imports.
2. China exports more net kg than it imports.
3. China imports less than twice the US mass despite over nine times the installations.
4. Japan supplies more than a quarter of Chinese imports by mass.
5. Japan supplies more than a quarter of US imports by mass.
6. China supplies less than 15% of US imports by mass.
7. Japanese exports to China **and** the US each agree with the recipient’s Japan-origin imports to within 20% of the latter, in net kg. Both must have support, even to score a miss.

Report each separately. No omnibus statistic or independence assumption. One quarter is the share for four equal sources, 15% is a judgment about direct US exposure and 20% is a material discrepancy in the [lab's earlier mirror study](../continuity/weights.md). A balance of items can disagree with a balance of kg if composition differs. If both countries draw materially on the same supplier, more automation in one could bid against the other. The test cannot establish how many suppliers inside Japan could expand, or a conflict probability.

Show estimates separately if they exist, discrepancies between sums of partners and world rows, each product alone, value versus mass, and 2022–24 history as exploratory checks (up to another 36 annual queries). Any additional classification, historical or monthly follow-up will be labelled exploratory. For all conclusions distinguish these headings from the broader industrial fleet.
