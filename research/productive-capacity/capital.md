# Which plant gains more when the software becomes free?

[Study](README.md) · [Country comparison](../export-entry/breadth.md) · [Numerical check](capital.py) · [Dependencies](../../frontier/knowledge.md)

A design costs 60. Waive the fee and give both plants the same budget of 100. The plant with **more kits and more acceptance slots** can complete one extra unit. The other can complete six. Bring the software forward a day as well, and the gap disappears.

These are constructed examples. The question is how much additional **finished output is possible by a deadline**. Orders, profit, wages, welfare and the value of an incumbent's business require other observations. The comparison holds quality and the acceptance test fixed.

## Two days and one design

Each unit needs one configuration, one acceptance slot, one compatible kit and 10 money units. Configurations arrive five on each day. They can wait. A slot expires at day's end. The kit can be fitted at the deadline with no further constraint. Setup is paid once if any units are made. All figures are invented.

| Plant | Kits | Slots on days 1, 2 | Fee 60 | Fee 0 | Fee 0 and all configurations ready on day 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Early | 12 | 11, 0 | 4 | 5 | 10 |
| Late | 10 | 0, 10 | 4 | 10 | 10 |

Early has more cumulative slots on **both** dates. Six expire unused even when the design is free. Late can draw on the five configurations that waited overnight. If acceptance capacity itself could be saved, both plants could finish ten. A change in how one input can be stored changes the comparison.

The [earlier simulation](worlds.md#team--organization--installation) changed price and speed together. Here the price intervention leaves the dates fixed. Accelerating the batch alone at fee 60 yields four at either plant. At fee zero it yields five extra units at Early. This interaction would be lost by adding two separately measured effects.

## The deadline test

Let $A(t)$ and $C(t)$ be cumulative eligible configurations and offered acceptance slots through day $t$, both zero at time zero. For a deadline $T$, the maximum number accepted is

$$D(T) = \min_{0\leq t\leq T}\{ A(t) + C(T) - C(t) \}.$$

At every dividing date, the line could have used at most the configurations then ready, plus the slots remaining after that date. Each date therefore gives an upper bound **even if managers idle deliberately**. Always taking the available work attains the smallest bound. Stopping at any lower integer target is feasible too. The argument allows empty periods, ties, zero capacity and arbitrary correlation between the two calendars.

The min-plus representation has a long history. [Becker and Fidler, section II, equation 1](https://arxiv.org/pdf/1506.04657#page=2) give a service guarantee and discuss time-varying servers. We derive equality from our discrete feasible schedules in [Flow.lean](../../proofs/ResearchLab/Economics/Flow.lean). We use no traffic distribution. The economic interpretation and choice of eligible work are ours.

Two useful consequences follow.

- **Replacing a supplier.** A second arrival schedule performs at least as well at the deadline for every possible review calendar exactly when its cumulative arrivals are at least as high on every date. A burst of slots on a date where it falls behind witnesses failure. This is a necessary test only if such calendars are allowed.
- **Speeding up one supplier.** Suppose no cumulative arrival count falls. With a fixed review calendar, the maximum strictly improves exactly when arrivals increase at **every** date attaining the old minimum. An unchanged tied date prevents an improvement. If the time-zero bound binds, faster arrivals alone cannot help.

This is one answer to the [aggregation problem](../data-centers/hourly.md#a-limit-we-can-prove). An annual total discards information a downstream user can require. The inventory and acceptance models differ in which resource carries forward.

## Work backward from a target

For $q>0$ finished units, let $K$ be compatible kits available by the deadline, $B$ the budget, $F$ the design fee and $p$ the charge per accepted unit. Feasibility is equivalent to

$$q \leq K, \qquad q \leq D(T), \qquad p q \leq B, \qquad F \leq B-pq.$$

To increase a baseline of $y$ by one, set $q=y+1$. Before commissioning a cheaper design, check **all** dates and kit availability for that target. A fee reduction cannot repair a failed physical test. When the tests pass, the last inequality gives the largest acceptable setup fee. At zero output there is no charge. This also covers a zero unit price.

The model assumes no cost for rejected work, no rework, no borrowing and no additional bottleneck between acceptance and installation. We allow any feasible schedule, including a choice to stop. An actual plant need not achieve the frontier. A per-call agent fee, a different acceptance test, staggered input payments or a shared reviewer serving rival orders can change the feasible set.

## When more capital helps

This comparison holds the physical ceilings fixed. Allowing the same [optional expansion](expansion.md) at both plants can reverse the ranking of gains.

Suppose a common change raises the maximum affordable quantity from $a$ to $b$. At a physical ceiling $h=\min(K,D(T))$, additional feasible units equal

$$G(h)=\min(b,h)-\min(a,h).$$

Below $a$ the gain is zero. Between $a$ and $b$ each additional usable unit unlocks one additional gain. Beyond $b$ the gain stays at $b-a$. For ceilings $l,h$, the higher one gains strictly more exactly when $a<b$, $l<h$, $a<h$ and $l<b$. This last condition matters. **Two very capable plants may tie.**

A ranking remains strict across every pair of capacities in two nonempty integer intervals exactly when the first plant's gain at its upper endpoint is below the second's at its lower endpoint. No probabilities are required. If capacities move together, restricting the possible pairs may sharpen the answer. A separate [inventory result](../export-entry/breadth.md#what-would-identify-the-gain) shows how much remains unknown even with perfect observations of commitments.

## What we borrowed and what is still open

| Source | Use here | What stays open |
| --- | --- | --- |
| [Jones, abstract, intermediate goods and weak links](https://www.nber.org/papers/w13834) | Test essential inputs with a fixed recipe. | Substitution, sector elasticities and equilibrium multipliers. |
| [Brynjolfsson, Rock and Syverson, abstract, complementary investments](https://www.nber.org/papers/w25148) | Separate reusable design expenditure from operating capacity. | Which implementation investments a real firm must make and how they depreciate. |
| [Acemoglu and Restrepo, abstract, displacement and new tasks](https://www.nber.org/papers/w25684) | Keep task allocation distinct from the output calculation. | Labor demand and the division of income. |
| [Peng et al., controlled HTTP task](https://arxiv.org/abs/2302.06590) and [Becker et al., randomized repository tasks](https://arxiv.org/abs/2507.09089) | The studies report opposite directions for elapsed work time in different settings. | A transferable acceleration factor or a causal change in acceptance throughput. |

These sources motivate alternatives. None supplies a numerical parameter to the theorem. For adoption decisions we still need to choose an objective, measure the alternatives and justify who can act on them. We have adopted no demand curve, market structure, equilibrium concept or assumption of profit maximization.

## Test the bridge to a real plant

For one product revision, record **offered** slots independently of observed completions, the instant each job first qualifies, opening backlog, kit compatibility, rework, actual price terms and accepted output. Freeze the target, deadline and quality test before observing outcomes. A recorded completion count above any dated bound challenges the time convention, resource accounting or data. Output below a feasible maximum alone says little about the bound. Check for unused eligible slots and missing constraints before estimating gains.

To separate price from speed, compare randomized fee relief and earlier access independently, preserving a common acceptance test. Include a joint arm, account for shared reviewers and compare on-time accepted units and total spend. Without this evidence the example gives no causal estimate.

## Verification

Run `just verify-capital` with locked development packages cached, then `just verify-proofs` with the [pinned Lean environment](../../proofs/). The [exhaustive tests](test_capital.py) enumerate schedules including deliberate idling for 7,381 arrival/slot pairs up to four days with counts 0–2. They compare every attainable output with the formula and the existing [queue implementation](worlds.py). Another 18,225 budget cases include zero prices and zero budgets.

- [ResearchLab.Flow](../../proofs/ResearchLab/Economics/Flow.lean) · `optimal`, `capped_feasible`, `deadline_iff`, `gain_iff`, `dominates_iff`. Counts are natural numbers.
- [ResearchLab.Capital](../../proofs/ResearchLab/Economics/Capital.lean) · `attainable_iff`, `setup_limit`, `output_iff`, `larger_gain_iff`, `robust_gain_iff`. Money uses integer ticks. `output_iff` needs a finite affordability ceiling. Use the direct criterion if funding permits arbitrarily many units.
- [Studies.Software](../../proofs/Studies/Software.lean) · `timing_reversal`, `design_free`, `faster`. The two-day example is proved from the stated calendars. Python and Lean are checked separately.

**Source trail.** Local arXiv snapshot `reading-04566c8439fd6f69`, abstract searches `"non-stationary" "service" "network calculus"` and `"AI" "developers" "experiment" "productivity"`, newest first, limits 5 and 4. Checked the [local reading comparison](../../frontier/graphs/capacity.factory.json), the service equation against the PDF and the economic mechanisms against the linked NBER abstracts. This purposive search does not establish novelty or field performance.
