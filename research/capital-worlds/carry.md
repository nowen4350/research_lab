# How expensive is a missed deadline?

**Two different US commitments changed places when the calendar changed.** An 8 GW immediate service had more room at the worst hour in 2026, while 24 GW with four hours to catch up went from feasible to infeasible. The harder constraint was a sequence of hours. Adding a fifth hour, paying for standby power, installing extra processors where power remained, or reducing the order could each solve this particular problem.

## Keep the same equipment

Freeze the [2024 ceilings on eight US areas](power.md#what-an-operator-can-promise-a-day-ahead). Each has additional computing equal to 5% of its peak and at most that much electrical headroom available for it. Realized usable capacity at a site is the smaller of the installation and positive slack below its old peak. Treat a missing demand observation as zero service there. Give the customer preemptible, identical processors everywhere, free instant reassignment between sites, no idle costs and constant output per unit of energy. This is a generous computation assumption and a restrictive electric contract. It cannot measure unused generation.

The unit is the electricity needed to finish a fixed amount of work. One GW of promised service means a fresh 1 GWh-equivalent of work every hour. The buyer commits before learning the year. When the hour starts, the scheduler observes available capacity, serves everything due immediately, then uses residual capacity on the oldest remaining work. Waiting at most D additional hours means the end-of-hour queue can contain no more than D times the hourly deferrable release. The deadline test needs no knowledge of future supply under these assumptions. Migration, restart, temperature and minimum job size can make this an upper bound.

## First annual comparison

Here we first compare two consecutive years using **each** year's own previous peak to set the limit and the 5% site equipment. The [first protocol](power-plan.md) tested location-specific jobs. The pooled comparisons were added after scoring. Power in GW.

| Test year | Installed | Mean usable | Largest constant total with fixed jobs per site | Immediate with perfect migration | Hours below full power |
|---|---:|---:|---:|---:|---:|
| 2024 | 26.968 | 26.881 | 5.125 | 17.991 | 329 |
| 2025 | 27.336 | 27.250 | 2.379 | 8.597 | 200 |

Fixed jobs allow advance choice of a different constant amount at each location, hence the sum of site minima. The mobile rate uses the minimum of the simultaneous sum. Even with free migration, the instant guarantee fell from 66.71% of installed equipment to 31.45%. The mean remained close to the full amount. In 2025, 99.69% of the energy for full operation fits. The worst pooled hour starts July 29 at 13:00 Pacific standard time. Filling every slot requires an additional 18.739 GW there and 747.46 GWh over the year. Even a constant 90% rate requires 16.005 GW peak help but only 383.69 GWh in total, concentrated in 91 hours.

## How much does time buy?

Repeat 2025 with the same backlog at both boundaries. Compute the greatest constant service consistent with every deadline. Each column fixes the fraction that cannot wait. Rows give the remaining fraction a maximum delay. Values are GW.

| Extra hours | All can wait | 25% immediate | 50% immediate | 75% immediate |
|---:|---:|---:|---:|---:|
| 0 | 8.597 | 8.597 | 8.597 | 8.597 |
| 1 | 13.654 | 12.268 | 11.041 | 10.037 |
| 2 | 18.410 | 15.780 | 13.654 | 11.041 |
| 4 | 24.855 | 24.029 | 17.194 | 11.463 |
| 8 | 26.924 | 25.880 | 17.194 | 11.463 |
| 24 | 27.250 | 27.241 | 17.194 | 11.463 |
| 168 | 27.250 | 27.250 | 17.194 | 11.463 |

At half immediate, the worst hour imposes a ceiling of 8.5971 / 0.5 = 17.1942 GW for **any** delay. More elasticity in batch work cannot resolve it. At zero immediate share and four hours, a block of 34 hours supplies 745.65505 GWh. At least 30 hours of newly arriving work must finish within it. Dividing gives 24.8552 GW. The verified full schedule achieves this universally necessary bound.

## A second summer

I froze [four service promises and an energy prediction](carry-lock.json) after seeing 2025 and [EIA’s October 2026 record-peak account](https://www.eia.gov/todayinenergy/detail.php?id=68305) but before scoring 2026. Keep the 2024 ceilings and the **same 27.3357 GW of computing**. The test covers 8,016 hours, January–November of both years. No extrapolation to December. Start empty and check deadlines to the cutoff. Both years also close with zero remaining work on these examples. Report the largest end-of-hour queue in GWh of work, including the missed work when a test fails.

| Promise every hour | Queue limit | 2025 high | Predicted 2026 | 2026 high | Result |
|---|---:|---:|---|---:|---|
| 8 GW immediate | 0 | 0 | Fail | 0 | Held |
| 16 GW, half immediate, four hours for the rest | 32 | 24.770 | Fail | 14.926 | Held |
| 24 GW, four hours | 96 | 71.129 | Fail | 100.914 | Failed |
| 26 GW, one day | 624 | 162.105 | Hold | 234.918 | Held |

The fifth call was at least 98% of full energy. **98.81%** fit in the 2026 period versus 99.71% in the matched 2025 period. That makes three predictions right. The hours with some shortfall rose from 176 to 633, but the lowest point improved from 8.597 to 10.510 GW. The new individual peak records that influenced my negative calls occurred on different days. A warning about peak levels alone missed the timing.

Between **09:00 July 1 and 18:00 July 2** on the fixed Pacific clock, 33 hours supplied 691.0865 GWh. At least 29 × 24 = 696 GWh had to be served. No earlier work, better forecast or smarter dispatcher could have pre-completed these new requests. The 4.9135 GWh difference is also the maximum queue excess. Three end-of-hour checks failed. Counting each breach as fresh lost energy would double-count some of the queue.

## Price three repairs

These results follow inspection of the failure. They describe how to cover this historical load, with no estimate of procurement lead times, site permissions or future weather.

* **Time.** One extra hour suffices. The extra backlog is equivalent to 4.9135 / 24 of one hour's arrivals. In a repeating replay of the eleven months, four extra hours permit 23.8306 GW and five permit 24.6360 GW. The live test did not require repetition.
* **New processors.** One extra MW can add at most 33 MWh during the binding block. A lower bound is 4,913.5 / 33 = **148.89 MW**. Only CISO and TVA had that much residual power above existing computing in every one of the 33 hours. Using that increment at either suffices even when it is switched off outside the block. This assumes more local electrical access up to the same overall area limit, a building with space and no idle load. Four areas passed an analogous 150 MW screen in the earlier 34-hour block. Two of those four failed this later screen.
* **Backup.** For 13 hours all existing processors were already busy, so extra power alone can help in only 20 hours. An ideal relocatable source needs at least 4,913.5 / 20 = **245.675 MW**. That much during those 20 hours is sufficient. A different strategy uses the same 4.9135 GWh as late as possible in two hours, with 1.8429 then 3.0706 GW. A real stationary generator may need much more capacity in total or may be at the wrong site.

Let X denote extra MW of processing that can run on existing headroom and Y additional MW of usable backup. The response of a joint investment at any hour is bounded by X plus Y if existing hardware had unused capacity, and by X alone otherwise. Feasibility requires

```text
33 X + 20 Y ≥ 4,913.5 MWh.
```

Both endpoints work, and so do their mixtures because we can split the work and resources. [The checker](carry.py) also dispatches eleven mixtures. With linear all-in prices m and b per MW for the same period and a known event, backup wins when **b/m < 20/33**. The threshold would change under start costs, location restrictions or reusable backup during other events. Extrapolating either MW number to an entire country would be unjustified.

## Does bad data decide it?

We retained the original sources, including unusual values. All 264 authority-hours in the binding July 2026 block have raw demand equal to adjusted demand. One missing adjusted hour in each eleven-month window is immaterial even if all of that site's processors could run. TVA's October 20 reading jumps from 17.477 to 44.377 and back to 17.804 GW against a 17.630 GW forecast. Replacing this one reading by the adjacent average changes no verdict.

Raw data have 95 pooled hours with some demand absent in 2025 and 138 in 2026. Counting every missing raw cell as a complete loss creates an additional fall failure in each period around the clock change. In 2025 all 25 PJM readings in that block are missing, along with three CISO readings. Giving all unknown raw cells full service instead restores the 2025 result. The 2026 July rejection survives both rules. Thus the **2025 admission depends on how one treats raw missingness**. Resetting caps and equipment to 5% of 2025 peaks for 2026 lets all four through. That is a different investment and contract.

## Which operations could move?

The [Phoenix field trial](https://arxiv.org/pdf/2507.00909v1#page=3) on 256 A100 GPUs reports a 25% cluster power reduction for three hours under negotiated workload rules. [Power limits and pausing](https://arxiv.org/pdf/2507.00909v1#page=4) were both used. It does not show the entire facility can stop, instantly relocate and resume. In [another workload analysis](https://arxiv.org/pdf/2609.05406), 95%-available relief conditional on realizing eligible curtailment falls from 2.51 MW over one hour to 1.95 MW over a day. The [Chinese engineering review](https://www.engineering.org.cn/sscae/CN/10.15302/J-SSCAE-2026.10.019) explains how rerouting to another site on the same constrained path can offset the first site's reduction and why cooling and catch-up should be metered.

A discriminating measurement would record admitted jobs, rejected jobs, promised latency, actual completions, idle power, incremental site draw and network movement at both ends. Compare the value of earlier access with the actual bill for installed hardware, emergency supply and lateness.

## What is proved

For aggregate available service g, arrival rate q, immediate fraction a and extra hours D, check a q ≤ g in every hour. Over a repeated cycle the mean must cover q. For any contiguous stretch of length L, including around the boundary, the required energy is at least (L − D(1−a)) q. The conjunction is sufficient as well. [PeakWindow.lean](../../proofs/ResearchLab/Economics/PeakWindow.lean) builds on the [earlier queue work](../constraint-tests/power.md). It proves this equivalence in `net_service` and `contract_iff`, an optimality test in `optimal`, and a conservative sufficient delay to attain the mean in `mean_attained`. For a finite prefix, `prefix_iff` proves the work-conserving test, `interval` the single-block obstruction and `blend` the combination of schedules.

[HourlyService.lean](../../proofs/Studies/HourlyService.lean) gives `july`, `extra`, `urgent`, `no_buffer`, `energy`, `transfer`, `repair` and `price`. These check selected consequences of the slot values, supply totals and upper bounds. The [solver](window.py) starts from the average and urgent limits, finds a violated window by a two-cycle backlog scan and decreases the rate to the implied rational upper bound. An independent pass checks each exact path and a matching positive cut. Observed counts, equipment placement, timing and suitability for migration remain external. See [commands and data](power.md#checks).
