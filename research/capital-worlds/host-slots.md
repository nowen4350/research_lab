# One more service slot can make a deal harder

Eighty-nine open-weight versions all had at least one affordable quote. If each requires one simultaneous job and each provider can accept two, at most **56** can be served. More capacity can first increase the number of jobs subject to a fight over priority. At the end a single indivisible shortfall is the hardest one for two equal parties to settle without transfers.

[How the menus were collected](hosts.md) · [Weighted alternative](workload.md) · [Capacity results](host-slots.json) · [Bargaining results](priority.json) · [Checks](hosts.md#checks)

## A market with 42 providers

The [anonymized menus](host-graph.json) preserve version-to-vendor incidence at the original 25% ceiling. Versions with identical choices and the same portfolio are grouped. Neither portfolio is a government or a geographic set of users. One order per version and equal capacity per vendor are stress assumptions. A job has the same size everywhere. Use this branch only to learn what the pattern of overlapping menus can do. For the more informative traffic-weighted comparison use the [other experiment](workload.md).

There are 58 menu classes. Of 89 versions, 51 have one eligible provider. Seventeen, including ten C and seven U, need the same one. This already forces that provider to take at least 17 jobs for complete coverage. A matching at 17 proves the bound is attainable.

| Uniform slots per supplier | Best total | Possible C at that total | Possible U | Positions disputed |
|---|---:|---:|---:|---:|
| 1 | 39 | 25–32 | 7–14 | 7 |
| 2 | 56 | 39–45 | 11–17 | 6 |
| 3 | 66 | 47–54 | 12–19 | 7 |
| 10 | 82 | 59–66 | 16–23 | 7 |
| 15 | 87 | 64–66 | 21–23 | 2 |
| 16 | 88 | 65–66 | 22–23 | 1 |
| 17 | 89 | 66 | 23 | 0 |

The possible totals for the two sides must sum to the best total. Disputed positions are the sum of both separate maxima less the best combined service. At two slots the parties together could use 62 positions if they each had priority over the other. Only 56 are available. A set of ten providers can serve up to 20 jobs and **only 36** rows have any option outside that set. The two endpoint schedules both attain 56. At three slots the combined maximum rises by ten but the sum of the two separate maxima rises by eleven. A growing pie can carry more conflicting claims.

With two slots the best combined total falls to 19 outside US headquarters and 44 outside China and Singapore. Requiring the exact lowest price lowers the original total from 56 to 45. Allowing twice the cheapest raises it to 66. Removing the price limit raises it to 69. Requiring recent uptime alone reduces 56 to 52. No measured capacity is inferred.

## The last position

From ten slots onward we can cover the other 72 without the supplier that serves the seventeen. With c slots at that supplier, c between 10 and 17, let j go to C and c−j to U. Every integer j from c−7 to 10 is feasible. Exactly D = 17−c positions separate the priority endpoints. In this range every division of these marginal positions is physically feasible.

Give each party a positive value per position and normalize away jobs it keeps under both endpoints. If bargaining fails, assume both pay for effort and a single contest selects one priority endpoint or the other. With positive total effort, a party wins with its fraction of total effort. Let v and w be the values to each side of winning all D disputed positions. We use risk-neutral parties, common knowledge, unit cost per effort and no repeat business. This is a deliberately narrow model of rent seeking. See [Wärneryd, pp. 4–5](https://sites.socsci.uci.edu/~mrgarfin/OUP/papers/Warneryd.pdf#page=4).

For D positive, let a = v/(v+w), b = 1−a. Equilibrium efforts are vab and wab. Net payoffs are va² and wb². They follow from a global best-response check, with both efforts strictly positive. The fallback consumes vw/(v+w) of resources. An agreement must give at least these payoffs to both parties.

A deterministic split is possible exactly when

    D max(a,b)² + 1 ≤ D.

To see why, the larger claim must leave a whole position for the other side. When that condition holds, rounding up the smaller side's guaranteed claim leaves enough for the larger one. The [proof](../../proofs/ResearchLab/Economics/QuotaContest.lean) handles both orderings. If D is zero, everyone can be served and the contest ends.

| Values per position | First positive D permitting agreement | Last few disputes with no deterministic split |
|---|---:|---|
| Equal | 2 | 1 |
| 3 to 1 | 3 | 1, 2 |
| 10 to 1 | 6 | 1 through 5 |

With equal values, moving from 15 to 16 slots improves service but eliminates the acceptable one-each split. Each would get one quarter of a position's value in the contest. Whoever is offered nothing refuses. At 17 slots no disputed position remains.

## Two ways to settle

A credible lottery over the two priority endpoints at the same odds as the contest saves both effort costs. It strictly improves both payoffs for any positive stakes. For one position worth one unit to each side, a winner able to pay the other party **any amount from 1/4 to 3/4** can also secure weak acceptance. This is consistent with [Fearon's discussion of side payments, issue linkage and randomization](https://www.math.fsu.edu/~mesterto/NewCourses/MAP5932/2016/PDF/PDF13/Fearon1995aExplanationsForWar.pdf#page=4).

This result predicts no rise in actual military conflict. Commercial capacity is often divisible over time. If jobs can wait, reserve different windows, switch models, or buy credible priority, the last-position problem may vanish. If the two parties cannot trust an allocation, [verification](settlement.md) itself becomes valuable. An empirical test would identify simultaneous deadlines, whether a job is divisible at the deadline, and what a supplier actually guarantees.

## What is proved

[ServiceMenus](../../proofs/ResearchLab/Economics/ServiceMenus.lean) proves `book`, `split`, `add_vendor`, `charge`, `upper` and `certified` for arbitrary finite menus and capacities. [ServiceList](../../proofs/Studies/ServiceList.lean) checks eight schedules and matching upper bounds, then `rivalry`, `requires_seventeen`, `separate` and `remaining`. The [reader](../../proofs/CheckHostPanels.lean) compares all 89 rows, 42 region codes, the 72-row plan and the actual witnesses. [QuotaContest](../../proofs/ResearchLab/Economics/QuotaContest.lean) supplies `gap`, `best`, `cost`, `lottery`, `swap`, `ordered`, `any_order` and `one`. [QuotaOffers](../../proofs/Studies/QuotaOffers.lean) checks `disputed`, `equal`, `odds` and `payment`. [Matching](host_slots.py) and [the bargaining game](priority_rents.py) run from the public projection. [Tests](test_host_slots.py) enumerate 512 small matching cases and 2,178 value and quota cases.
