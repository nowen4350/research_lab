# Can a small bilateral trade share cause a large production loss?

**Yes under some order rules. The trade share alone cannot tell us which rule applies.** With one set of 2024 accounts and exactly the same bilateral stop, the US can meet 99.00% of weighted final orders if inputs can freely change users within each industry. With limits on which deliveries a plant can accept, that ceiling is 88.91%. If another quarter of remaining foreign goods fails to arrive, it is 75.23%. In a separate experiment, standing orders can transmit much deeper cuts from batch to batch.

These are conditional comparisons. There is no conversion from these percentages to GDP, physical tonnes, jobs, deaths or odds of collapse. The accounting weights are contemporaneous basic-price values. Use [actual item counts](cooling.md), [fuel tonnage](refiners.md) and [material balances](materials.md) to test the mechanisms.

[What the accounts measure](#what-the-accounts-measure) · [Limits on substitution](#what-can-a-factory-accept) · [Other countries](#can-everyone-get-the-same-extra-supply) · [Repeated orders](#where-does-a-collapse-come-from) · [Doubling](doubling.md)

## What the accounts measure

We use [Eurostat's FIGARO](https://ec.europa.eu/eurostat/en/web/esa-supply-use-input-tables/database) [industry-by-industry series naio_10_fcp_ii4](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/naio_10_fcp_ii4?format=TSV&compressed=true) for 2022–24. The [metadata](https://ec.europa.eu/eurostat/cache/metadata/en/naio_10_fcp_esms.htm) and [classification](https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/datastructure/ESTAT/NAIO_10_FCP_II4?references=descendants) distinguish the supplying industry, destination and using industry. [figaro.py](figaro.py) checks 11,060,700 unique rows in the file, with all three values present, 50 areas and 64 industry classes. Some areas group countries. For each year the balance including primary rows, inventory changes and valuables closes at the displayed precision.

Build a separate network for each year. A unit is a million euros of that year's sales at basic prices. A coefficient is an input purchase per unit of a producer's positive sales. The final book includes government, households and nonprofits serving households (P3_S13, P3_S14, P3_S15) plus gross fixed capital formation (P51G). Signed changes in inventories and valuables (P5M) are outside the book. A stock change cannot supply a starting stock level. In 2024 these changes net to 0.369% of recorded gross output and sum in absolute value to 0.738%.

We hold composition and prices within each class fixed. That makes a fraction of the same orders intelligible. A euro of production from two suppliers can still buy very different things. Do not sum transactions along a chain as incremental wealth or read year-to-year nominal changes as physical growth. Real exports may embody imported parts. [The supplier evidence](chains.md) can distinguish a disclosed component from a finished product's customs origin.

### Trace the first purchase from the other country

Start with an area's final orders and walk backward along proportional cost shares. Absorb each path the first time it reaches the other country, including at the final purchase. Stop any unspent share. Separate the indirect paths by where the immediate buyer of that first purchase sits. A path through several countries still contributes at most once.

| Final orders and source sought, 2024 | Direct final | Via buyer in final market | Via third-area buyer | Any first visit |
| --- | ---: | ---: | ---: | ---: |
| US all, China | 0.79% | 0.46% | 0.54% | 1.79% |
| US goods, China | 5.46% | 0.93% | 2.59% | 8.98% |
| US electrical equipment, China | 15.58% | 0.96% | 4.43% | 20.97% |
| US machinery, China | 4.65% | 1.54% | 2.52% | 8.70% |
| China all, US | 0.33% | 0.54% | 0.45% | 1.32% |
| China goods, US | 0.63% | 0.78% | 0.72% | 2.13% |

Goods are agriculture, extraction and manufacturing (sections A–C). Values in a row can differ by rounding. This is a cost allocation. It cannot identify ownership or the fraction of products that would fail without a part. Conversely a small irreplaceable input can halt a much larger order.

For this trace only, divide by the larger of input cost and positive sales. Eleven of 3,200 positions otherwise spend over 100% in 2024. The excess totals 13.77 parts per million of positive sales. [origin_trace.py](origin_trace.py) bounds unresolved mass by 10⁻¹² per node after 55 steps in 2024. Deleting purchases from the source by buyers in the final market without redirecting their weight isolates the third-area portion after direct final orders are removed. No normalization correction enters the production models.

On the selling side, gross Chinese sales to the US are 0.85% of China's positive sales. Tracing domestic inputs to produce these exports requires activity equivalent to 2.20% of Chinese gross sales. The reverse figures are 0.36% and 0.63%. These denominators count intermediates and describe activity tied to current customers. They do not measure how much income is lost if that activity can find another buyer.

## What can a factory accept?

In [market_allocation.py](market_allocation.py) set both directions of recorded China–US deliveries to zero, including services. China and the US are the table's own areas. Other areas stay distinct. In the local runs, surviving imports and exports are fixed. An additional loss is a fraction of goods **still** due to the US from other areas. It is a way to represent interrupted deliveries irrespective of the cause. There is no assumed timetable, route, method or probability of interdiction.

For each local industry i, domestic output plus surviving imports must cover surviving exports, all intermediate input requirements and final orders served. Production stays between zero and baseline sales. Every final class stays between zero and baseline demand. No extra stocks, overtime, price response, change in recipe or income feedback enters the main comparison. The unshocked model reproduces 100%.

| 2024 local comparison | Maximum total | Maximum total with acceptance limits | Common floor across every final class without those limits |
| --- | ---: | ---: | ---: |
| US, direct stop | 99.00% | 88.91% | 68.31% |
| US, direct stop and 25% further loss | 97.21% | 75.23% | 56.78% |
| China, direct stop | 99.82% | 98.90% | 88.03% |

**Read across with care.** The first two columns maximize the same total. The third changes the goal to the largest fraction that can be supplied in *every* class. A loss concentrated in one class can make this guarantee low even if the aggregate is high. The third column does not predict a uniform cut.

In the first column the planner can reassign surviving supply of an industry to any domestic user of that class. The second applies a separate limit to each material input relationship. If input i once cost at least 0.1% of user j's output, j can use at most 110% of its surviving receipts of i, including domestic sources. All deliveries still compete for the same supply. Smaller links remain in the input bill but have no separate acceptance cap. More acceptance never creates additional goods.

**This is an unmeasured assumption.** With a 10% allowance, applying the limit to every positive input reduces the US direct result to 84.91%. Applying it only to inputs costing at least 1% lifts it to 97.38%. At the 0.1% cutoff, increasing the allowance from zero to 25% lifts the result from 82.47% to 95.93%. [compatibility.py](compatibility.py) reverses the question. Reaching 90% requires about **11.8%** additional acceptance in the direct case and **40.7%** after the extra loss. These are uniform model thresholds. Measure actual alternate qualifications, shared tooling and acceptance times before selecting a value. In particular, equal cost shares can hide wildly unequal switching costs.

The pattern holds across the three separate vintages in [market.json](market.json). Under the direct stop the US maximum with the illustrative limits is 85.29%, 87.09% and 88.91%. China's is 98.49%, 98.35% and 98.90%. These accounts share methods and estimates. They are sensitivity checks, not independent historical interruptions.

For the unrestricted common floor, doubling just the output ceiling of textiles, apparel and leather lifts the US floor from 68.31% to 84.63%. In China doubling rental and leasing raises it from 88.03% to 96.91%. Keeping services open instead takes China's floor to 97.16%. Both are clues to aggregation and export commitments. A single service row cannot establish industrial superiority. [mobilize.py](mobilize.py) selects the largest capacity contribution to a dual upper bound and re-solves. [Doubling a final order](doubling.md) asks a different question.

### Does timing change the answer?

[timing.py](timing.py) divides stationary orders into twelve equal months, resets unmet orders and gives one month of cover only for lost goods. Extra domestic ceilings and surviving imports can then each grow by 10% in four equal steps, starting after two or eight months. Extra imports are capped at each class's loss. No attempt is made to combine these assumptions with the acceptance limits.

| US average common floor over twelve months | No stocks | One month only | One month and early ramp | One month and late ramp |
| --- | ---: | ---: | ---: | ---: |
| Direct | 68.31% | 70.95% | 76.24% | 72.51% |
| Further 25% loss | 56.78% | 60.37% | 64.90% | 61.71% |

Separately, if we uniformly reduce all manufacturing ceilings, the otherwise flexible US maximum crosses below 90% at a reduction of about 18.18% for the direct stop and 14.32% with further losses. This diagnoses how much extra damage would be needed. The model supplies no frequency for that damage. The [actual monthly import test](cooling.md) shows why equal months and generic stocks can conceal a shortfall.

## Can everyone get the same extra supply?

No independent promises of spare production are allowed in [the joint model](multilateral.py). Output in an area supplies its own and other areas' deliveries **once**. Surviving international links can shrink or fill to their remaining limit, domestic deliveries can grow on existing links, and redirected goods must have a buyer and a feasible input bill. The US and China no longer each get to assume all unaffected partners will honor existing commitments. Each column below solves its own objective.

| 2024 shock, illustrative acceptance limits unless marked | Best world total | Best guaranteed minimum of each area's total |
| --- | ---: | ---: |
| Bilateral, free domestic reassignment | 99.91% | 99.79% |
| Bilateral | 97.06% | 93.89% |
| Also withhold 25% of Chinese goods to third areas | 96.59% | 93.86% |
| Instead lose 25% of remaining goods to US | 93.81% | 82.54% |
| Both additional losses | 93.36% | 82.54% |

The two additional losses affect disjoint sets of flows. The table shows an important distinction between withholding inputs from other producers and preventing delivery of their finished goods. The latter shock is bigger here. Equal percentages act on different bases. The last two rows share a binding country guarantee to displayed precision even as the world total falls. With free reassignment and only the bilateral stop, requiring a common floor for every class in every area gives 75.60%. It is possible for a world total to be almost preserved while particular orders go unfilled.

## Where does a collapse come from?

[waves.py](waves.py) replaces planning with unchanged surviving orders. One batch is ready. Each seller divides output over its surviving book, subject to the order caps. Each producer then needs the previous batch's inputs, including every positive recipe entry in the strict runs. No new suppliers, over-ordering, transfers between users, demand response or changes in recipe. Surplus inputs expire unless the experiment carries goods forward. A round is a production step of unspecified duration. There is no mapping from round 12 to December.

| US final orders filled, strict recipes | Round 1 | Round 2 | Round 6 | Round 12 | Mean over 12 rounds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct, proportional | 99.21% | 78.05% | 48.09% | 21.53% | 49.41% |
| Direct, proportional and bank goods | 99.21% | 78.05% | 50.11% | 22.85% | 50.58% |
| Direct, intermediate orders first | 99.21% | 67.95% | 61.56% | 61.34% | 65.23% |
| Further 25% loss, proportional | 98.34% | 66.12% | 36.03% | 14.77% | 39.46% |
| Further loss, halfway to intermediate priority | 98.34% | 58.67% | 44.21% | 38.96% | 49.15% |
| Further loss, intermediate orders first | 98.34% | 51.22% | 42.46% | 42.05% | 47.85% |
| Both additional losses, proportional | 98.34% | 65.95% | 33.14% | 12.66% | 37.48% |

The initial sacrifice under priority is real within the experiment. Partial priority wins the twelve-round mean in the further-loss comparison even though full priority finishes higher. Giving an input to a producer missing a second required part can waste the first one. In a one-step example with x units already delivered, complement c, future value v and diversion d, net gain is `v [min(x+d,c) − min(x,c)] − d`. If v exceeds one, divert only enough to fill the complement gap, limited by available orders. At x = 1, c = 1.5 and v = 2, half a unit beats either zero or one. This does not prove a globally optimal rule for the network.

As a sensitivity test allow outside stocks to fill holes on inputs costing under 1% of the user's output and carry surplus goods. With proportional delivery in the direct case the last US fraction becomes 58.09%. The extra US cover used amounts to 0.090% of twelve rounds of intermediate orders by value. The intervention presumes correctly matched stocks for each recipient, including availability elsewhere in the world. No such stockpile was measured. All 54 paths record the assumed rule and separate outside cover.

### A counterexample small enough to check by hand

One unit of production needs 0.20 back as input. Before the loss, 0.18 comes from the current batch and 0.02 from abroad, leaving 0.82 for final orders. The imported 0.02 disappears. With the old domestic split, each next batch is 90% of the previous one. By the twelfth batch final deliveries are under 32% of the original and can get arbitrarily small. Protecting the old 0.18 order stabilizes deliveries at 0.72. Raising that order to 0.20 sustains **0.80 forever**, or 97.56% of the old final book, and no larger constant final delivery is feasible. Identical missing imports admit all three outcomes.

This distinction motivates the empirical work. Check which orders were raised, how much final demand was curtailed and whether a downstream buyer actually received both complementary parts. The [Iran comparison](iran.md) and [export restrictions](refiners.md) show that real systems change orders, divert supply and draw stocks. Do not transfer oil's shares to manufactured goods.

## Checks and limits

- [Rationing](../../proofs/ResearchLab/Economics/Rationing.lean) proves `price_bound`, `ceiling`, `bracket` and `relax`. A feasible vector is a lower witness. For `A x ≤ b`, `0 ≤ x ≤ cap`, objective c and any nonnegative row weights y, an upper witness is `b·y + cap·max(0,c − Aᵀy)`. [certificates.py](certificates.py) reconstructs integer thousand-euro recipes and rational feasible allocations and prices for 27 local problems. The outward bounds differ by at most two parts per billion of the final book. [TradeSpread](../../proofs/Studies/TradeSpread.lean) proves `separates` and `outside` for the three selected 2024 US brackets, gaps above 10 and 13 points conditional on checked witnesses and the same positive denominator. [CheckTradeStop](../../proofs/CheckTradeStop.lean) checks the bracket endpoints. Python checks source conversion and witness inequalities. Lean does not read the entire matrix.
- Joint solves use floating point with primal violation limited to 0.0001 million and relative objective gap to 10⁻⁶. These 19 solutions have weaker numerical assurance. [Generated checks](examples_market.py) include 60 small economies, 420 joint solves, 60 integer order grids and exact examples. [Replay instructions](README.md#replay) separate short tests, the raw data and the large optimization.
- [FirstVisit](../../proofs/ResearchLab/Economics/FirstVisit.lean) proves nonnegative mass, an upper bound on omitted paths including cycles and monotonicity under deletion. [OrderRules](../../proofs/Studies/OrderRules.lean) applies `remaining_cost` and `handoff` for nonnegative final orders and column budgets at most one. [FixedOrders](../../proofs/ResearchLab/Economics/FixedOrders.lean) and [Priority](../../proofs/ResearchLab/Economics/Priority.lean) establish feasibility, conservation, the constant-service ceiling and the one-step choice. The applications are `fixed_case`, `sustaining`, `same_loss`, `eventually`, `protect_orders`, `blocked_orders` and `middle`. Their numbers are exact examples. No theorem makes a measured buyer follow one of these rules.

[Pichler and Farmer](https://arxiv.org/pdf/2101.07818) compare rationing and optimization for different shocks. [A Japanese production network study](https://arxiv.org/abs/2410.05595) motivates splitting coarse products, and [work on third-country trade](https://arxiv.org/abs/2603.12128) motivates tracing beyond the last exporter. See [the local search record](search.json). All thresholds here are exploratory. The evidence most likely to change the answer is a panel of qualified replacement orders and completions with dates, quantities and both accepted and rejected alternatives.
