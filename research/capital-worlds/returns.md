# Can cheap software make an economy less concentrated?

**Yes, when the software was a cost of opening each site.** Suppose one large plant can save one setup bill at the cost of longer trips. In a normalized example, cutting setup from 0.40 to 0.20 makes two plants cheapest at the same output. The number of owners is still open. One company can operate both.

This is an idealized extension of the [Sraffa discussion](../productive-capacity/scarce180.md). [Sraffa’s 1926 article, immediately before note 4 and the later discussion of individual markets](https://www.hetwebsite.net/het/texts/sraffa/sraffa26.htm) limits the constant-cost approximation to small changes under restrictive conditions. He also describes firms that could produce more cheaply but struggle to attract customers. The article gives neither a flat supply curve for the entire economy nor a prediction of inevitable monopoly.

## One factory at the center

Take a disk of radius H. To the left there are ρ units of A per square kilometer. To the right there are ρ units of B per square kilometer. One of each yields one useful pair. Each unit moved one kilometer costs one distance unit. This is a transport model of a recipe. We leave reaction energy, yield losses and waste out. Resources are exhausted once, so q means cumulative pairs. To read q as a sustainable annual flow we would need the endowment to renew each year.

Sending the nearest resources to the origin minimizes travel because swapping a selected point with any nearer unused point of the same type saves distance. The resulting radius r satisfies

    q = ρ π r² / 2      for 0 ≤ r ≤ H
    total haul = 2 ρ π ∫₀ʳ s² ds = 4 q r / 3
    marginal haul = 2 r.

**Twice as much output takes 2√2 times the hauling.** The input quantities and recipe are linear. Rising cost comes from the distance to the next pair. With one-dimensional deposits the same argument gives total cost proportional to q². In three spatial dimensions the exponent is 4/3. Under a speed limit v and simultaneous one-way trips to the center, a deadline T restricts r to min(H, vT) even with unlimited vehicles. Shortening the queue for a design has no effect on that limit.

## Move production to the boundary

Allow A and B to meet anywhere, with no further shipment of the result. Every route between opposite sides must cover at least the sum of their perpendicular distances from the diameter. No selection beats using the two strips closest to the dividing line. Matching each point to its mirror attains that lower bound. This is a different technology, since it allows processing along the entire boundary.

For strip depth h let s = √(H² − h²). Integrating the length of each vertical slice gives

    q = ρ [ h s + H² arcsin(h/H) ]
    total haul = 4ρ (H³ − s³) / 3
    marginal haul = 2 h.

Near zero q is about 2ρHh. Total hauling is then about **q² / (2ρH)**. The more flexible technology has the steeper initial exponent, yet costs less at every positive quantity. For a unit disk with unit density the two cost levels are

| Share consumed | Center | Boundary | Boundary as share of center |
|---|---:|---:|---:|
| 1% | 0.002094 | 0.000123 | 5.9% |
| 25% | 0.261799 | 0.077358 | 29.5% |
| 100% | 2.094395 | 1.333333 | 63.7% |

At exhaustion both marginal distances reach 2H. If the finished product must return to the origin, add that cost and solve again. If instead A and B occur together in repeatable neighborhoods, copying the same process in each neighborhood gives flat unit cost at multiples of one plant's output. Time, geological depletion and congestion are distinct mechanisms.

## When to build a second plant

Switch to regions that **can** be replicated, each with its own compact supply area and local buyers. This is a separate experiment from dividing one depleted disk. For q positive, a site has setup f, running cost v per pair and haul coefficient t. In output units with radius √q its cost is

    C(q) = f + v q + t q^(3/2).

For positive f and t average cost reaches its minimum at q = (2f/t)^(2/3). At total Q the cheapest two sites each produce Q/2. A single site is weakly cheaper than **every** two-site split precisely when

    f ≥ (1 − 1/√2) t Q^(3/2).

The right side is the haul saving from splitting in half. At t = 1, Q = 1 and f = 0.4, average cost is already rising, yet the second site would cost more than it saves. The upward slope starts at f below 0.5 for that Q, while two sites first save money below about 0.293. For the unit-density half-disk example t = 4√(2/π)/3. With zero running cost and Q = 1 the split saves 0.31159 before setup.

| Setup per site | One site | Two | Three | Four |
|---|---:|---:|---:|---:|
| 0.40 | **1.464** | 1.552 | 1.814 | 2.132 |
| 0.20 | 1.264 | **1.152** | 1.214 | 1.332 |

The equal-site bill for n sites is nf + vQ + tQ^(3/2)/√n, convex in positive n. A plant that would receive no orders can remain closed. The table compares active sites. If software lowers v equally, the site choice stays fixed. If it lowers freight cost t instead, larger plants become attractive. A cost paid once per owner can favor multi-site ownership even when each site shrinks. For evidence that different software costs can move firm concentration in opposite directions, see [the Census comparison](scope.md).

Flat unit cost by itself leaves a tie between one and many suppliers. Strictly decreasing average cost for the same good over the relevant range makes one producer cheaper than splitting its quantity. Actual market power also depends on entry, contracts, replication rights and buyer switching. Test this by tracking owners and establishments separately when a site-level license disappears.

## Where the physics matters

- **Stoichiometry.** For a fixed recipe A + B → C, the achievable number of reactions cannot exceed min(A,B). Adding A alone after B runs out buys zero. Replicating both stocks doubles the bound. This is a constraint on ratios.
- **Separation.** Take a different process, reversible separation of a binary ideal gas at constant temperature and pressure. Per mole of recovered target, minimum non-expansion work divided by RT is −[x ln x + (1−x) ln(1−x)]/x. It grows from 5.60 at 1% target to 7.91 at 0.1%. At a fixed composition it is constant per mole. See [MIT lecture 10, PDF pp. 2–3](https://ocw.mit.edu/courses/5-60-thermodynamics-kinetics-spring-2008/3988daf72a369ebfa696cf67b7b43518_5_60_lecture10.pdf#page=2) and [the equal-pressure thought experiment](https://web.mit.edu/course/16/16.unified/www/FALL/thermodynamics/notes/node54.html). Real processes may use much more. Entropy alone gives no general quadratic industry cost.
- **Fields.** [An inverse-square force](https://openstax.org/books/physics/pages/18-2-coulombs-law) has [potential energy varying as 1/r](https://openstax.org/books/university-physics-volume-2/pages/7-1-electric-potential-energy) up to sign and reference level. Work requires integrating force over distance. Pair count, geometry, cancellation and screening matter. A power in a force law does not specify the elasticity of output.

## Replay

The [Lean file](../../proofs/ResearchLab/Economics/SpatialCost.lean) proves `ResearchLab.SpatialCost.minimum` for nonnegative normalized radii with 2f = t m³, `balanced` for the same total quantity and nonnegative haul cost, and `single_iff` for a positive equal split. The catchment cost function is an explicit input. The continuum geometry and reversible-work derivations above are mathematical arguments outside Lean. The [tests](test_returns.py) check quadrature, all pairings of small reflected sets, derivatives, endpoints and the split threshold.

Run `just verify-returns` for the [models](returns.py), `just verify-returns-data .local` for five [sources](returns-files.json) in `.local/returns/v1/`, and `just verify-proofs` for [the formal checks](../../proofs/CheckActiveLines.lean). [Dependencies](../../frontier/lineage/returns.json).

Local searches used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, both abstract indexes, all years, newest first, four displayed per query. Searches for `"sraffa" "returns"`, `"sraffa"`, `"economies of scale" "transport costs"`, `"returns to scale" "transport cost"`, `"optimal transport" "urban" "scaling"` and `"power laws" "transportation costs"` returned 0, 2, 8, 1, 1 and 0 records. No displayed abstract supplied the geometry or an estimate of the three costs.

[Release returns-v1](../../releases/returns-v1.json) pins this calculation. Run `just replay returns-v1 returns`, `just replay returns-v1 returns-data` and `just replay returns-v1 knowledge` with the pinned environment and inputs.
