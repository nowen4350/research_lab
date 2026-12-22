# Reserving a slot for a later case

A check should earn more than its fee and the expected value of the future work it displaces. The [Lean threshold](../../proofs/ResearchLab/Information/OpportunityCost.lean) gives the comparison. Here we estimate that displacement from 48 stable training queues. We also give a planner the exact arrival probabilities, without revealing future cases.

Mean total loss per eight arrivals, including skipped cases, over 5,000 paired queues per row. Lower is better. Intervals are 95% Monte Carlo intervals for estimated minus immediate.

| Queue | Arrivals | Immediate | Estimated | Known law | Difference |
| --- | --- | ---: | ---: | ---: | ---: |
| Shipments | Stable | 25.81 | 21.63 | 21.63 | −4.18 [−4.32, −4.03] |
| Shipments | Late surge | 40.53 | 30.93 | 27.53 | −9.59 [−9.76, −9.42] |
| Rereads | Stable | 41.03 | 39.05 | 39.05 | −1.98 [−2.11, −1.85] |
| Rereads | Late surge | 61.44 | 56.64 | 52.49 | −4.79 [−4.93, −4.66] |

All four constrained comparisons passed. All four 16-slot controls agreed exactly. The surge leaves room for improvement because training only saw stable arrivals. The intervals condition on one training draw and invented distributions. The same paths recur in the controls. These are 40,000 queue evaluations, with 20,000 independently generated test queues.

Run `just verify-frontiers` for [enumeration tests](test_slots.py) and exact [results](slots-results.json) replay against the [protocol](slots-protocol.md) and [decision digest](slots-lock.json). The next step used [existing chest X-ray readings](../second-read/stream.md).
