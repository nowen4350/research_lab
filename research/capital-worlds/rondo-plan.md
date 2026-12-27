# Can better scheduling double the useful size of a robot fleet?

27 December 2026 UTC. This is a partially sighted retrospective comparison. It asks if a software change can substitute for extra accelerators on fixed hardware. [RONDO](https://arxiv.org/pdf/2612.00673#page=7) evaluates a robot policy in simulation on eight Huawei Ascend 910C processors. The unit is a reported simulation episode. Claim no plant productivity, sampled population of factories, maximum possible throughput or causal national effect.

## Information available

I have read the abstract, parts of the methods and result discussion including figure captions on pages 7–10 and the appendix table headings. I have seen high RONDO goal success rates at 24 and 32, some lower ones at 48, 93.4–98.8% cadence at 24, 41.7% at one 48 setting, some Round-5 and Round-1 comparisons, and the claimed collapse of native and Kairos serving. Inspecting the PDF drawing format exposed the first two small baseline bars and two higher bars on page 9. I have not read the per-seed appendix results or digitized the bars. The PDF, including embedded text, is already downloaded. **The 16-robot load is the specific transfer check**. I have seen that its table exists, not its results. All calls and the hash of the PDF will be committed before looking at the tables.

## Rule and population

Use pages 15–16, all four loads (16, 24, 32, 48), four workload and rate pairs, all six reported policies per load, five seeds, no pruning. For each seed, assume the two reported percentages have a common set of episodes and weights. The customer accepts only a completed task with no missed control deadline. Let G and C be the reported goal and cadence percentages. The overlap can be anywhere from max(0, G+C−100) to min(G,C). Widen each input by 0.05 percentage points on each side, clipped to [0,100], to cover rounding to the displayed tenth. If precision differs use half the last displayed unit, documenting the change. Average bounds across seeds with equal seed weights. Compare also to bounding only the two averages. A lead is guaranteed if its lower bound exceeds the other upper bound. No independence between outcomes or seeds is assumed.

For each policy and workload give credit for a load only if its lower bound reaches 60%. Take the largest such tested load or zero if none. Do not interpolate missing loads. A doubling requires a nonzero reference and at least twice its credited load. For an alternative customer multiply load by the lower bound divided by 100. This is accepted completions if each robot receives one trial with the same marginals. Choose the largest resulting score, breaking ties toward fewer robots. No assertion that every robot finishes in a fixed time, or that all trials would be independent. Use Round-5 as the fixed comparator throughout. Also check the best of all fixed K separately.

## Five calls

1. At load 16 RONDO has a guaranteed lead over Round-5 in at most one of the four settings. My conjecture is that extra scheduling is worth less under light load.
2. At 16 at least three settings have a credited Round-5 load of 16 at the 60% floor. Count that load alone.
3. At 24 RONDO has a guaranteed lead over every fixed K simultaneously in at least two settings.
4. Across all four tested loads, RONDO doubles a positive credited Round-5 load in at least two settings.
5. For RONDO the alternative customer chooses fewer than 48 robots in at least three settings.

Use the committed digest as the decision record. Compare to the figure with a tolerance of 0.2 percentage points per displayed bar against the unadjusted seed mean, flag any exceptions, and keep the seed table primary if it is internally consistent. Record the consistency check on the paper's reported means, the number of evaluated settings, the worst case for any switch and whether totals of completed episodes affect interpretation. Check sensitivity at 50% and 70% after scoring without changing the five calls.
