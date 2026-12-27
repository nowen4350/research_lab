# How much remote work can the robot avoid?

**A small local controller can save most calls to a remote model on two carefully specified tasks.** It could improve the usefulness of older or less capable hardware. The right unit is the cost per accepted piece including failures. The published call counts cover successful episodes only. Here is how expensive the missing attempts would have to be to erase the saving.

## Two physical tests

In [VLA-ULAP](https://arxiv.org/pdf/2609.18663#page=8), an SO-101 robot moves a ping-pong ball into a bowl or a glue stick into a cup. The hybrid uses a local ensemble between calls to a remote policy. Each task has 100 demonstration episodes for training the base policy. The [protocol and counts](https://arxiv.org/pdf/2609.18663#page=27) describe 50 evaluations at training placements and 25 at held-out placements per policy and task. The objects and tasks remain familiar. The aggregate fractions give no independent sample of factories.

| Task and policy | Training positions | New positions | Remote calls in successes | Calls per success in that subset |
|---|---:|---:|---:|---:|
| Ball, remote | 41/50 | 22/25 | 1,088 | 17.27 |
| Ball, hybrid | 48/50 | 22/25 | 359 | 5.13 |
| Glue, remote | 47/50 | 25/25 | 1,368 | 19.00 |
| Glue, hybrid | 48/50 | 25/25 | 390 | 5.34 |

At new positions the observed counts match exactly between policies. Equivalence in future trials remains unknown. The apparent improvements in total successes are entirely at previously seen positions. Also, the number of successes in common between policies at the same positions cannot be read from these totals.

## Charge for missing work

Let the old and new policies record A and B calls on S and T successful episodes respectively. Let f be the number of hybrid failures. If the old policy made zero calls on failures and the hybrid made b calls on each failed episode on average, the hybrid still uses fewer remote calls per delivered success precisely when

```text
b < (AT/S − B)/f.
```

Allowing calls on the old failures can only help this comparison. The [authors](https://arxiv.org/pdf/2609.18663#page=27) stopped clear failures early. They report only final valid trials after recollecting infrastructure failures. The number of remote calls during these failures is unobserved. The inequality addresses unsuccessful valid attempts. It cannot bound unrecorded retries.

| Task | Hybrid failures | Break-even average b | Minimum saving at b ≤ 30 | At b ≤ 113 |
|---|---:|---:|---:|---:|
| Ball | 5 | 169.98 | 57.9% | 23.6% |
| Glue | 2 | 498.50 | 67.6% | 55.6% |

The 60-second trial clock targets 30 actions per second and 16 actions per decision. Under a **hard** cap of 1,800 actions, full chunks apart from the final one and no retries, there are at most 113 decisions. Even charging every decision to the remote model gives the second sensitivity. The target rate alone is no hard limit. The first sensitivity approximates the requested three-quarters local schedule, with 30 a scenario. With no cap, the sign remains open. For example 170 or 499 remote calls per failed attempt, respectively, can reverse it when old failures are assigned zero calls.

## Where the work moved

The physical trials use a local Mac path. [Separate measurements](https://arxiv.org/pdf/2609.18663#page=28) on an A6000 and a Jetson Orin Nano estimate model inference work with idle energy removed. Camera capture, communication, queueing and actuation are outside the estimate. Whole-robot energy, accepted pieces per hour and the effect on the factory's peak power bill remain unmeasured.

Under a fixed budget for remote calls the success-only ratios would support 3.37 or 3.56 times as many completions at the respective rates. Local computation, synchronized peaks, task mix and missing work can all eat that gain. Apply the ratio to an [execution model](execution.md) only after matching the service. A robot still needing remote calls raises demand for local prediction hardware and retains some reliance on servers. Offloading three quarters of its decisions does not make three quarters of the fleet autonomous.

A useful follow-up would preserve the same material input, operator budget and number of scheduled line hours. Freeze the task and acceptable quality, alternate policies, log every timeout, full retry, local decision, remote call and recovery and score accepted output against full energy and peak server use. Include tasks outside the training distribution. [Error recovery](../productive-capacity/robotics.md) can change the ranking even when nominal throughput increases.

## Checks

[ServiceMix.failure](../../proofs/ResearchLab/Economics/ServiceMix.lean) proves the exact robust test across the missing work. [ExecutionScale.counts and overturn](../../proofs/Studies/ExecutionScale.lean) verify the two conservative savings in sign and the smallest reversing integer averages. [The calculation](execution.py) produces [six cases](execution.json). [Tests](test_execution.py) check both endpoints and alternative failure counts. See the [full replay](execution.md#checks).
