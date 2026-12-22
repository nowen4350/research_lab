# When does free coding deliver more working systems?

In a ten-day simulation two teams delivered 40 extra configurations after coding became free and instantaneous. When a parts shipment stopped for four days, **none of those 40 extra configurations became working installations by day ten**. The order backlog moved downstream. This is an invented counterexample to extrapolating local gains, not a forecast.

Run `just worlds` with Python and the [pinned Lean version](lean-toolchain). Run `uv run --locked python -m pytest -q research/productive-capacity` for the numerical checks. The separate [copper](copper.sql) and [freight](freight.sql) queries need warehouse data.

## How small models compose

A component accepts a dated flow, retains state and emits a dated flow. Name the units, capacity owner and handoff order. Each day a queue with backlog q, arrivals a and capacity k releases min(q + a, k) and retains the rest. Downstream service can start on the same day. The output of one stage becomes the next stage’s input. At a shared service, sum arrivals before applying capacity. At assembly, require one of each compatible input. Convert units explicitly. For a feedback loop, specify a lag before feeding the result back.

[Open dynamical systems](https://arxiv.org/abs/1408.1598) motivate this separation of components and connections. Our discrete implementation uses simple counts. A complete organization can expose deliveries and costs to another model while retaining queues internally. Replacing it by average output loses timing and shared dependencies. When two products consume the same stock, allocate it once. Simulate common shocks jointly before averaging outcomes.

### Team → organization → installation

[Simulation](worlds.py). Each team receives 12 requests a day. It can discover and specify 10 and code six. Two teams share review and 20 releases per day. Each completed step costs 2, 5, 3 and 1 units respectively. Discovery includes finding sources and checking access. The experiment changes only coding, from six to unlimited and from five to zero. No initial backlog, failures, fixed payroll, infrastructure costs or demand response.

| Daily shared reviews | Normal deliveries | Free-code deliveries | Free-code waiting for review | Ten-day spend before → after |
|---:|---:|---:|---:|---:|
| 12 | 120 | 120 | 80 | 1,480 → 880 |
| 16 | 120 | 160 | 40 | 1,480 → 1,040 |
| 24 | 120 | 200 | 0 | 1,480 → 1,200 |

Spend includes work in progress. With 12 reviews the other 40 unfinished requests remain in discovery. One could save work by limiting starts. Neither this experiment nor an agent’s elapsed time establishes the human counterfactual. To isolate prior knowledge, randomize tasks across source hints present/absent and coding assistance on/off. Block by familiarity, require identical checks and record search, access, implementation, verification, correction and maintenance separately.

For 16 reviews, add a site starting with 16 kits. Every working installation consumes one configuration and one kit. With 16 kits arriving daily we install 120 versus 160. Removing deliveries on days 5–8 leaves 112 kits in total. Both paths install 112, with 8 versus 48 configurations still waiting. This assumes interchangeable parts, unlimited installation labor and no substitution. Different compatibility rules require a matching problem.

### Location → delay → rework

[Transport experiment](leadtime.py). A single serial attempt takes A = queue + manufacture + transit + inspection hours. Each rejection independently incurs feedback delay F before restarting the entire attempt. For rejection probability r below one, expected time T satisfies T = A + r(F + T). Thus T = (A + rF)/(1 − r). After n completed attempts the chance of still waiting is rⁿ. This measures order-to-acceptance lead time. In a pipeline the interval between successive deliveries can be much shorter.

| Route | Queue | Transit | Feedback | Mean hours | Late at 50 hours |
|---|---:|---:|---:|---:|---:|
| Near | 2 | 2 | 1 | 15.25 | 0.8% |
| Far | 2 | 14 | 1 | 30.25 | 4% |
| Near, busy | 16 | 2 | 1 | 32.75 | 20% |
| Far, physical return | 2 | 14 | 14 | 33.50 | 20% |

All use six manufacturing hours, two inspection hours and 20% rejection. The farther route wins over the busy neighbor when feedback travels digitally. Requiring a physical return reverses the choice. Co-location can suggest a relationship. Geography alone establishes neither a purchase nor a time advantage.

For scale, block candidate pairs by compatible product and active period, then use a spatial index for neighboring facilities plus a sample of distant alternatives. Cache distances for unique site pairs. Compare size and industry alone, then add distance, then observed transit and stock availability. Hold out buyers and years. Include distributor and headquarters controls, compare recall against exhaustive small regions, and retain unknown links as unlabeled. Use procurement evidence for validation. Never infer a specific facility’s suppliers from proximity alone.

### Do actual freight flows show locality?

Run `just collections sql --collection freight-v1 < research/productive-capacity/freight.sql`. The [FAF6.0 release](../../data/collections/freight-v1.json) has 26,796 domestic state-pair and mode rows across four selected [commodity groups](https://faf.ornl.gov/faf5/data/FAF5%20User%20Guide.pdf#page=8) in 2022. All have origin, destination, mode, weight and value. These are modeled flows. This exploratory benchmark measures concentration within states, not straight-line distances or link probabilities.

| Commodity | Within state by value | Independent | Within state by tonnage | Independent |
|---|---:|---:|---:|---:|
| 32 Base metals | 39.99% | 4.75% | 42.64% | 5.65% |
| 33 Base metal articles | 41.61% | 4.33% | 47.86% | 6.36% |
| 34 Machinery | 40.68% | 3.79% | 47.64% | 3.76% |
| 35 Electronics, electrical and office equipment | 38.93% | 5.35% | 49.21% | 5.28% |

For each commodity and mode, independently pair the observed origin and destination distributions. Expected same-state weight is the sum across states of outbound × inbound / mode total. Pool by weight, separately for dollars and tons. This controls for the prominence of large shipping states within each mode. It leaves commodity mix within groups, distance, warehouses, reporting assumptions and state size unresolved. Two neighboring towns may straddle a border. A within-state shipment may cross hundreds of miles. Most value crosses borders in all four groups, so keep distant candidates.

### Can we avoid comparing every pair?

The [procurement study](../procurement-locality/) compares 5,713 awards against matched shuffles. It observes recipient and performance addresses. To build a wider candidate pool cheaply, [distance.py](distance.py) indexes geographic points in a temporary SQLite R-tree in RAM. Run `python research/productive-capacity/distance.py .local/collections` with SQLite R-tree support and the [us-v1 cache](../../data/collections/us-v1.json).

Map latitude and longitude to unit vectors. A radius of d km on a spherical Earth of radius R corresponds to a chord of length 2 sin(d / 2R). Query a box extending that far in each coordinate and check the remaining chords exactly under the same spherical model. This avoids longitude wraparound and polar special cases. Never use this as a hard geographic cutoff for all possible suppliers.

With 33,791 Census ZCTA points, every 500th sorted point as a probe and a 50 km radius, the 68 probes would require 2,297,720 non-self comparisons. The index returned 8,643 candidates to refine. All 5,784 directed hits agreed with exhaustive comparison. The audit executes both paths deliberately. This measures candidate reduction, not wall-clock speed or verified supply links. No pair list is saved.

### What Lean proves

[Five theorems](Worlds.lean) cover one-queue conservation, cancellation of an internal handoff, saturation of a shared reviewer, a perfect-information bound for two equally weighted scenarios, and the scaled queue-versus-transit comparison at common feedback and rejection rates. They verify arithmetic under assumptions. They do not verify the Python interpreter, empirical parameter choices, independence or optimality of a procurement policy.

## When does a tail matter?

Suppose a failure costs 10,000 units and prevention costs 50 and eliminates failure. Compare a known risk of 0.1% with a hidden state that occurs 1% of the time and carries a 10% failure probability, otherwise zero. Both give the same 0.1% marginal probability. With one binary outcome and fixed consequences, expected loss without prevention is 10 in both. Uncertainty by itself adds no penalty.

Now pay one unit to learn about the hidden state. For each signal choose the cheaper of prevention and conditional expected failure loss. Net information value is the best prior loss minus expected optimized conditional loss minus the fee.

| Signal about the high-risk state | Net value |
|---|---:|
| Perfect | 8.5 |
| 90% sensitivity, 1% false positives | 7.055 |
| 90% sensitivity, 20% false positives | −1 |
| Uninformative signal at known risk | −1 |

A negative value means skip the purchase. This is a mixture example, not evidence of a heavy-tailed distribution. For shared exposures, draw one latent state per affected group. For example, 100 conditionally independent items have mean 0.1 failures either way. Expected **pairs** failing together are 4,950 × E[p²], or 0.00495 versus 0.495. That hundredfold difference matters if simultaneous failures exhaust a backup. A symmetric distribution can matter too. The decision depends on the loss function, dependence and whether evidence changes the action.

## A material bridge grounded in data

Run `just collections sql --collection production-v1 < research/productive-capacity/copper.sql`. These are 2017 BEA commodity purchases in millions of dollars from the [locked benchmark](../../data/collections/production-v1.json).

| Commodity → purchasing industry | $M | Share of buyer’s intermediate inputs |
|---|---:|---:|
| Nonferrous smelting and refining excluding aluminum → copper processing | 8,081 | 44.897% |
| Copper processing → communication and energy wire and cable | 2,843 | 37.892% |
| Wire and cable → transformers | 43 | 1.786% |
| Copper processing → transformers | 627 | 26.038% |
| Wire and cable → copper processing | 143 | 0.794% |

The reverse edge illustrates why recursive traversal needs a stopping rule. Commodity-to-industry purchases do not trace a lot, distinguish all metals in the upstream category or identify a vendor. [DOE’s transformer study](https://www.energy.gov/sites/prod/files/Large%20Power%20Transformer%20Study%20-%20June%202012_0.pdf#page=13) describes the physical role of windings. Check product specifications and alternatives before turning these dollar flows into a mass balance. Keep a bill of materials, a purchase record and a model estimate as separate edge types.

## What would change behavior?

Treat these as rival mechanisms to test before carrying the production model into an economy.

- [Coase, The Nature of the Firm](https://onlinelibrary.wiley.com/doi/10.1111/j.1468-0335.1937.tb00002.x). Buying a service entails search, contracting and monitoring. Compare changes in outsourcing when AI reduces supplier discovery versus internal coordination. Record switching, audit and qualification costs.
- [Keynes, chapter 12 on long-term expectations](https://www.marxists.info/reference/subject/economics/keynes/general-theory/ch12.htm). A cheaper design need not trigger a factory investment. Model an irreversible capacity decision with uncertain utilization and financing. Compare committed orders with announced plans.
- [Veblen, The Theory of the Leisure Class, chapter IV](https://www.gutenberg.org/files/833/833-h/833-h.htm). Visible status can enter demand alongside fit, quality, comfort and habit. Randomize whether a label and price are visible to peers while holding the item fixed. Private preference and perceived quality can also produce brand premiums. Product variety alone cannot distinguish them.
- Institutions can limit the feasible set before price competition starts. Compare procurement rules, eligibility, warranties and audit requirements across periods. Preserve policy dates and check for pre-existing trends before attributing changes to a rule.

Build a small ensemble with fixed demand, induced demand and eligibility constraints. Hold out entire firms and future periods. Score delivery quantiles, backlog and decision regret against a constant-throughput baseline. Keep model disagreement visible. Use the [two-scan study](../growth-feasibility/) for a separate example where an observation model changes the inference.

## Source trail

Local title searches across the PubMed full-pubmed26n1767-e21942ab6af869c6 and arXiv reading-04566c8439fd6f69 snapshots returned four results for “compositional dynamical systems”, 13 for “software development productivity”, 44 for “conspicuous consumption” and three for “tumor volume doubling time lung cancer”. These exploratory searches missed relevant work. Retrieve the two specific abstracts with `python -m papers --json show arxiv:1408.1598` and `python -m papers --json show pmid:39368222`. The economic texts above are external reading. No historical text was used to fit a parameter.
