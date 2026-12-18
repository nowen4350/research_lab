# What if an alert takes a vehicle away from other deliveries?

**One saved delivery can cost three others.** Three short jobs each need one time slot. A long job needs three. All four are due at the end of slot 3 and share one vehicle.

| Service order | On time | Change |
| --- | --- | ---: |
| Short, short, short, long | Three short jobs | 0 |
| Short, short, long, short | Two short jobs | −1 |
| Short, long, short, short | One short job | −2 |
| Long, short, short, short | Long job only | −2 |

An alert flags the long job. With an unchanged outcome for everyone else, acting on that alert could only leave the total unchanged or improve it by one. Prioritizing the long job actually makes the total **two worse** in this example. Counting only the flagged job would reverse the conclusion.

Run `python3 research/early-warning/spillover.py` for the example and the small exhaustive checks. `just logic` also verifies the general proofs and independently enumerates feasible totals in Prolog.

## What can counts alone tell us?

Let `N` be the number of jobs, `S` the usual on-time count, `M` the number flagged and `D` the change in total on-time deliveries. Allow up to `K` unflagged jobs to change outcome in either direction. Assume no other restrictions on the assignment of binary outcomes.

$$
-\min(M+K,S) \le D \le \min(M+K,N-S).
$$

At most `M+K` outcomes can change. We can lose only existing successes or gain only existing failures. Either endpoint and every intermediate integer are feasible. For example, to attain a gain of `d`, put as many of `d` original failures as possible among the flags, then switch the remaining chosen failures outside the flags. Use successes for a loss. `K=0` recovers [the original bound](README.md). The cap alone allows changes even when there are no flags. Set `K=0` in that case if no action is possible.

If we also know that `X` flagged jobs usually succeed, the exact range becomes

$$
-X-\min(K,S-X) \le D \le M-X+\min(K,N-M-S+X).
$$

The flagged group can lose up to `X` successes or gain up to `M−X`. The other group can lose at most `S−X` or gain at most `N−M−S+X`, with each change capped at `K`. Every integer in each range is feasible. Their sums fill the combined interval.

## The vehicle restricts the possibilities

Let `T` one-slot jobs precede the flagged job, which takes `L` slots, with `1 ≤ L ≤ T`. Everyone is available at time zero and due at `T`. There is no idling, splitting, extra vehicle or change in duration. Move the last job ahead of `r` short jobs. It finishes on time exactly when `r ≥ L`. It displaces `min(r,L)` short jobs.

- **Any position.** With a cap of `K` displaced jobs, the possible changes are all integers from `−min(K,L−1)` through zero. If `r < L`, the move loses `r` short jobs and saves none. Otherwise it saves one at the cost of `L`.
- **Move only if the flagged job will be saved.** The choices give zero, plus `1−L` if `K ≥ L`. There can be gaps. In the example, −1 disappears. With a cap of two, the only permissible policy is the original order.

| What we know for the four jobs | Possible changes |
| --- | --- |
| One flag, three usual successes, no spillovers, unknown overlap | −1, 0, +1 |
| The flagged job usually fails, no spillovers | 0, +1 |
| The flagged job usually fails, up to three others can change | −3, −2, −1, 0, +1 |
| One vehicle, any position | −2, −1, 0 |
| One vehicle, move only if saved | −2, 0 |

The model counts every on-time delivery equally. If saving the priority delivery is worth `w` ordinary deliveries, a successful move has value `w−L` before other costs. The objective needs to be explicit. The [flight alert test](../transit/) can check prediction errors with a known price. It cannot recover the consequences of changing a queue.

## Verification and scope

[Lean](Warning.lean) proves feasibility of a net change using binary flips, both ranges, reduction to the original case, displacement and the two scheduling rules. [Python](spillover.py) builds one unit at a time, tracking actual changes, and simulates each job's completion time. [SWI-Prolog](warning.pl) instead enumerates feasible before and after counts and uses the number of short jobs that can finish after each insertion.

Through ten units, the [comparison](check.py) checks **2,431** summaries with unknown overlap, **5,005** with fixed overlap and **440** queue settings under both rules. The earlier 506 no-spillover checks still run. These checks concern feasibility in invented systems. They do not measure how often a spillover happens.

The general issue of one unit's treatment affecting another is called interference. The local PubMed title query `lab-papers search '"causal inference with interference"' --scope title --source pubmed --order oldest` returned two papers in `full-pubmed26n1767-e21942ab6af869c6`. [Hudgens and Halloran](https://pubmed.ncbi.nlm.nih.gov/19081744/) discuss direct and indirect effects. The vehicle assumptions and derivations here are our example.
