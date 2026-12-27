# When does a better robot slow the line?

**A robot that misses fewer parcels can take longer to finish the order.** Across two million picks, an Amazon team reduced misses while increasing the frequency of picking up several parcels at once. The buyer needs one more comparison. How long does each mistake block the line after the robot tries to fix it?

Give every warehouse and competitor instant, free software. Turn on the AI. It runs the warehouse, reschedules work and coordinates repairs. From each shift’s failures it builds reinforcement learning environments, tests new ways to pick and deploys the winners. Nobody writes or integrates code. Execution still costs money. Let the buyer keep any working policy and vary how much time physical recovery takes.

## Two experiments on parcels

**Production.** Amazon’s Robin fleet tested different ways to choose the next parcel. With centered picks, the heuristic failed on 89,378 of 1,158,353 attempts. Learned ranking failed on 72,789 of 1,160,005, a **1.44 percentage point** reduction. These are two arms of [Li et al., 2023, Table III, p. 9](https://arxiv.org/pdf/2305.10272v2#page=9). The broader deployment exceeded 200 million picks. Hardware varied and the authors identified worn suction cups among failures ([pp. 2, 8](https://arxiv.org/pdf/2305.10272v2#page=8)).

**Test cells.** A later Amazon team tried adjusting the pick itself. The control already used learned ranking. In one million physical picks per arm, misses fell from 22,310 to 18,015, down 19.25%. Multiple-item picks rose from 0.84% to 0.89%. A miss can require another attempt or human help. [Li et al., 2025, pp. 6–8, Tables 2–3](https://arxiv.org/pdf/2506.09765v1#page=6) give no matched time lost per event. The prose labels both groups C in one comparison. The calculation uses the C and T rows in the tables. Both studies come from the operator. Different controls and possible changes in parcel mix and hardware preclude reading them as a time series.

## The time a buyer can afford

**Thought experiment.** Apply the second study’s rates to first attempts on one million parcels, each ultimately accepted once. Assume 1,000 normal cycles per scheduled hour including common changeovers and other stops. Hold infeasible picks and other losses equal. Give each type of error the same mean recovery time under either policy. Count only extra time blocking completion, including rework and intervention, without double counting.

At the printed rates the buyer avoids 4,295 misses and gets 500 extra multiple picks. The new policy saves **4,295 × time per miss − 500 × time per multiple pick**. It finishes sooner if separating parcels takes **less than 8.59 times** as long as recovering a miss.

| Recovery assumption | Control parcels/hour | New parcels/hour | Hours saved per million |
|---|---:|---:|---:|
| 1 cycle per miss, 12 per multiple pick | 890.38 | 889.04 | −1.705 |
| Automatic separation cuts 12 to 6 | 932.22 | 933.35 | +1.295 |
| Keep 6 and halve miss recovery to 0.5 | 942.01 | 941.26 | −0.8525 |
| 1 and 6, dispatch limited to 900/hour | 900 | 900 | 0 |
| Instant recovery for both errors, open dispatch | 1,000 | 1,000 | 0 |

**Both policies get faster in row three and the old one regains the lead.** Fixing misses cheaply erodes the value of preventing them. Rounding each multiple-pick rate to the nearest 0.01 percentage point allows roughly 400–600 extra events. All three signs survive that range. Sampling and transfer uncertainty remain open.

Dispatch runs concurrently with enough buffer. In row two the extra bill for inference, training, handling and spares must fall below the value of 1.295 released hours to win on time alone. At a 99.9% price cut include 0.1% of the incremental software bill. A buyer can decline the slower switch.

Grant perfect sensing, fast accurate physics, autonomous repair and correct quality decisions too. The AI can foresee trouble, reroute work and restore the equipment. If both policies lose zero time to these errors, their difference disappears. A shared limit of 900 departures per hour still binds. If the AI also changes the normal cycle or expands dispatch, measure both again. This example sets no ceiling on a redesigned line.

## The price of serial delay

At one cycle per miss and six per multiple pick, the apparent improvement buys 1.295 hours per million first attempts. A controller that holds up **every** such attempt by another 4.662 milliseconds uses up that entire saving. Latency hidden by other work does not count. With 400–600 additional multiple picks, extra serial delay below 2.502 ms always wins on time, while 6.822 ms or more never wins. These figures ignore any other change in the normal cycle and assume open dispatch.

[Studies.Autonomy.latency](../../proofs/Studies/Autonomy.lean) proves the bounds in whole microseconds for the `faster` predicate, with exactly the recovery and rounding assumptions above. The [reader](../../proofs/CheckAutonomy.lean) compares the counts, cycle assumptions and cutoffs with [the joint calculation](autonomy.json) in `just verify-proofs`. For a different test, [choose a controller in simulation and score its performance on hardware](sim-choice.md).

## What robots have learned

[RoboGen, pp. 4–5, 9, 19](https://arxiv.org/pdf/2311.01455v3#page=4) generated scenes and rewards and chose among learning methods. Its 77.4% mean across 69 selected tasks measured learning success in simulation, judged from video given correct training instructions.

[Luo et al., June 2026, pp. 6, 8, 15–17, 19](https://arxiv.org/pdf/2606.11767v2#page=17) trained expert policies in 2,048 parallel MuJoCo environments. Calibration reduced mean absolute contact timing error from 426 to 96 milliseconds. Separately, pretraining the touch encoder raised successful blind lifts on ten held-out objects from 2/50 to 11/50 physical trials, five per object. Appendix C.1 says both arms disabled calibration. Table 1 reports the same final count with calibration. Count it once. Simulation required a 1.5 cm lift, hardware 3 cm. Faster physics buys more trials. To credit higher fidelity, repeat with identical scoring and vary calibration alone.

[Physical Intelligence, December 2026, pp. 8–10, Fig. 7](https://www.pi.website/download/pi1.pdf#page=10) reported 9.9 successes per evaluation hour for π₀.₇ and 30.6 for π₁. Over 10,000 episodes and 600 hours span models and hundreds of prompts in eight new environments. This vendor benchmark leaves factory downtime unknown.

## Who fixed the robot?

[BMW, February 2026, pp. 4–5](https://newsroom.bmwgroup.com/global/download/a786b113-bef4-4ef6-b469-ede6be03df3c/20260723114741495-701.pdf#page=4) reports over 90,000 components moved in about 1,250 operating hours within ten months at a deliberately selected, highly automated body shop. [Figure, Deployment Overview and Hardware Reliability](https://www.figure.ai/news/production-at-bmw) describes eleven months of deployment. Zero interventions per shift and over 99% placement accuracy were targets. Neither report gives accepted output per scheduled line hour. The supplier redesigned wrist electronics after forearm failures. Learning from failures, restoring the current machine without help and keeping the whole line running are three separate achievements.

## A discriminating test

Freeze the order mix, quality rule, policy versions and paid execution budget before assigning matched shifts at random. Cross both policies with the first three recovery settings. Follow every assigned parcel through rework, diversion or rejection. Record accepted departures per scheduled line hour, human and remote assists per thousand, fault and changeover minutes, backlog and total cost per accepted parcel. Link each error to nonoverlapping lost minutes. Check whether the measured recovery ratio predicts the winner on another line. Require higher throughput at equal quality and lower cost at matched volume. Report uncertainty across shifts and count failed shifts.

## Replay

Run `just verify-autonomy` for [arithmetic](robotics.py), [results](robotics.json) and [tests](test_robotics.py). Run `just verify-autonomy-data .local` with the archived inputs. The [ledger](robotics-files.json) records local searches, gaps and seven sources. Only a short extract of the π₁ report could be archived. [Dependencies](../../frontier/lineage/robotics.json) separate observations from assumptions.
