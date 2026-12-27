# Can a cheap test tell a robot team what to fix?

**Simulation picked the best robot controller twice and misdiagnosed the costliest omission twice.** Give every team free software, integration and training environments. Compute and equipment time still cost money. A specialist might earn a premium for discovering the mistake once. A reusable rule can undercut that premium on the next job.

## Two decisions on unfamiliar objects

[Watch Less, Feel More, pp. 5–6, Table III and Fig. 3](https://arxiv.org/pdf/2502.14457v1#page=6) reports 500 physical attempts on unseen household objects. A Peking University and Galbot team tested five systems, each on 50 door and 50 drawer attempts. Success required grasping the handle and opening past 80% of travel. Failed grasps count. The team reports manual tuning and gives no independent site test.

**Deploy one of five.** The full system won both simulated tests (93%, 96%) and both physical comparisons (**40/50, 42/50**). Each alternative lacked one component, an easier contest than [choosing among competing controllers](sim-choice.md).

**Qualify one upgrade.** Imagine four workcells, one per omission, with equal workloads and upgrade costs. One can return to full performance. Pick the largest loss below, in percentage points of success relative to the full system.

| Omitted component | Door, sim test | Door, real | Drawer, sim test | Drawer, real |
|---|---:|---:|---:|---:|
| Distillation and adaptation from past observations | 16 | 18 | 22 | 24 |
| Variable impedance control, which lets the arm yield | 11 | **40** | 6 | **40** |
| Motion rewards | 7 | 16 | 9 | 14 |
| Training randomization | 4 | 14 | 5 | 20 |

Both simulated training and test scores favored restoring distillation. Restoring impedance control instead gained **22 more points on doors and 16 on drawers**. The authors describe protective stops under position control without giving counts. The opening threshold was easy to specify. Predicting when the real arm would stop was harder.

**How good is good enough?** The deployment winners lead by 14 points each. The repair margins are 22 and 16. Opposing errors can close a gap by twice their size, so simulator errors strictly below **seven points per cell** guarantee all four choices at the printed rates. Seven permits a deployment tie. Only configurations can be paired across settings.

## What twenty physical trials buy

To choose a door upgrade, sample five of the 50 drawer trials for each incomplete system. Pick the fewest successes, breaking ties by the worse door simulation score. Reverse the jobs and repeat. We average over all draws without replacement, independently per system. This exploratory replay uses published counts seen before design. The averages describe these records only.

| Gain per 100 attempts in the restored cell | Doors | Drawers |
|---|---:|---:|
| Simulator alone | 18 | 24 |
| Uniform random choice | 22 | 24.5 |
| Twenty trials on the other job | 29.18 | 30.35 |
| Always restore impedance control, chosen in hindsight | 40 | 40 |

Across all 24 tie orders, minimum pilot gains were 25.63 and 28.48, both above random choice. If a trial costs one successful opening, the stated pilot beats simulation alone starting at **179 door or 315 drawer attempts per cell**. Divide 20 by the unrounded probability gain and take the next integer.

Change just the target job. If better position control rescues 12 of 30 door failures or 9 of 28 drawer failures, the pilot **loses** 1.51 or 2.93 points even before cost.

## What the machine learned

The US [DrEureka study, pp. 4–6](https://arxiv.org/pdf/2406.01967v1#page=4) generated rewards, trained policies and fed scores and training statistics back into search. With physics randomization off, omitting a safety instruction raised simulated speed from 1.70 to 1.83 m/s but dropped physical speed from 1.21 to zero. The simulator rewarded an awkward gait ([Table XVI, p. 27](https://arxiv.org/pdf/2406.01967v1#page=27)).

With physics randomized, the team tested all 16 generated configurations on hardware. The parallel procedure ran in three hours against ten and twenty for two iterative methods ([p. 7](https://arxiv.org/pdf/2406.01967v1#page=7)). Elapsed time leaves total compute cost open.

Average speed reached **1.66 m/s** against **1.32** for a human design trained for multiple speeds. The best reached 1.83. That selected winner beat the human design by about **0.35, 0.58 and 0.31 m/s** with socks, on turf and on a sidewalk ([Fig. 5](https://arxiv.org/pdf/2406.01967v1#page=7)). The authors [did not test a simulation-only selection rule](https://arxiv.org/pdf/2406.01967v1#page=9). On a robot hand, average rotation rose 1.43 radians while time to drop fell 3.71 seconds within a 20-second test.

**Execution time can change the winner.** At 84% drawer success, taking 20% longer per attempt ties the 70% alternative on openings per hour. In [480 separate robot episodes, Fig. 6](https://arxiv.org/html/2506.07339v2), real-time chunking took 97 versus 76 ms for inference yet led on average fraction completed per second even with 100 or 200 ms added. Computation can overlap motion.

## Who keeps the premium?

Routine reward coding jobs can disappear if demand and exception work fail to absorb the released hours. A faithful simulator or perfect verifier of the whole job could automate qualification given enough search. A pass signal alone teaches little when nearly every early attempt fails. An apprenticeship can pay if hands-on practice shortens resets. A [PhD](doctoral.md) has a stronger case if graduates repeatedly diagnose unfamiliar failures faster than apprentices and capture enough savings to repay training. These studies measure neither wages nor employment.

Give autonomous systems, apprentices and specialists the same tools, orders and execution budget. Freeze choices before revealing new fixtures. Score accepted output per [scheduled hour](robotics.md) and per dollar including failures. Parity across sites would weaken the case for paid diagnosis. These labs cannot rank countries. On matched US and Chinese lines, larger US gains over local baselines on both measures would overturn a Chinese advantage for those jobs.

## Replay

From the repository root run `PYTHONPATH=. python research/productive-capacity/relearn.py` in the locked environment. Append `--root .local` for the three archived inputs under `.local/relearn/v1/`. The [reader](relearn.py) checks the vector bars against axis ticks and the default against Table I. [Searches and inputs](relearn-files.json) · [Results](relearn.json) · [Tests](test_relearn.py) · [Dependencies](../../frontier/lineage/relearn.json).

[Release relearn-v1](../../releases/relearn-v1.json) pins this calculation. Run `just replay relearn-v1 relearn`, `just replay relearn-v1 relearn-data` and `just replay relearn-v1 knowledge` with the pinned environment and inputs.
