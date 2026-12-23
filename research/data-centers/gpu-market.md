# Do GPU listings mean that AI demand has stalled?

**The strongest warning here concerns how fast expensive equipment can start earning money.** The [Hacker News discussion](https://news.ycombinator.com/item?id=51027798) points to one broker. Its catalog mixes offers, canceled orders, future capacity and posts already marked sold. Two rental benchmarks move in opposite directions for five GPU families over the same fortnight. None of these sources counts the hours customers bought.

This is an exploratory check on December 23, 2026. We wanted to see whether the public evidence could distinguish weak demand from delays in bringing machines online. We examined every page of two sale categories, one specific buyer request and two public pricing panels. We chose the comparisons after looking at the data.

## A site can have enough megawatts and still miss the job

A [US buyer](https://gpumart.com/rfqs/sourcing-2-5-mw-liquid-cooled-colo-capacity-us-q1-2027-16x-gb300-nvl72-racks-ks7p81lni6) wants 2.5 MW of IT power in Q1 2027 for 16 GB300 NVL72 racks. It specifies at least **140 kW per rack**, direct-to-chip cooling and a facility water loop.

- A [Northeast campus](https://gpumart.com/listings/northeast-us-colocation-1-5-mw-air-feb-2027-5-mw-liquid-jul-2027-vera-rubin-ready-t78rjddq9w) advertises 6.5 MW. Its February 15 target covers 1.5 MW of air cooling. Its 5 MW liquid-cooled phase targets July 12. Both dates depend on signing by December 31. The listing is marked available. Neither phase as described meets the Q1 request.
- A [Georgia project](https://gpumart.com/listings/peachstone-georgia-ai-colocation-4-mw-initial-capacity-liquid-cooling-option-q1-2027-gm-276-8ydbaywu2q) targets the end of Q1 with approximately 4 MW. The provider still needs to confirm uncommitted IT power and engineer the cooling. Two private [offers](https://gpumart.com/listings?category=Colo) also mention Q1 liquid cooling for GB300. These are leads. We have no confirmation of a match or a failed search.

Of 40 colocation posts, one was marked sold, five were private and 34 had public details. Twenty of those said available and 14 said coming soon. Twelve had a numerical rack density. The highest displayed figure was **35 kW**, using the high end of any range. The other 27 posts without a Sold badge have unknown density under this rule. High-density projects may selectively withhold specifications. This is a check of a single public field, with no estimate of national scarcity.

## What was actually for sale

On the [linked first page](https://gpumart.com/listings), 18 of 30 entries offered colocation. Only 12 were in the GPU category. Across the [full GPU category](https://gpumart.com/listings?category=GPUs) we found 94 distinct post IDs. The unit is a post, which may cover one part or many systems.

| Status at capture | Posts |
|---|---:|
| Marked sold | 48 |
| Public condition field says new | 18 |
| Public condition field says used | 6 |
| Public detail omits condition | 1 |
| Private with no Sold badge | 21 |

**Titles alone misled us.** All nine titles mentioning used, recertified, refurbished or rebuilt equipment were marked sold. The detail pages revealed six used offers among the remaining 46. If we accept the public fields and vary the 22 missing fields, the possible used count spans 6–28 of 46. This sensitivity check ignores other clues in the titles. It gives no history of arrivals, realized prices, sale dates, duplicate stock or time on market.

Three private titles report canceled orders. The advertised arithmetic is [25 racks](https://gpumart.com/listings/2fcbbc0b-dc5e-4a9d-9da9-b44cc35b3a66) × [72 GPUs](https://www.nvidia.com/en-us/data-center/gb300-nvl72/) plus [250](https://gpumart.com/listings/6ec4a8c0-2063-4e1f-8475-816f1afbe22b) and [120](https://gpumart.com/listings/8440cd42-28f5-48ec-b335-27c469cc0bfe) servers × 8 GPUs. That gives **4,760 GPU positions if the lots are real and disjoint**. We cannot verify possession, prior use, the original buyer, a cancellation rate or the cause. [GPU Mart](https://gpumart.com/) separately warns that advertised supply and purchase requests do not establish ownership or booked sales.

The [original poster](https://news.ycombinator.com/item?id=51027799) also suggested supplier pressure and export restrictions. Testing those explanations would require purchase terms or evidence of blocked deliveries tied to these orders. We have neither.

The thread's $200 billion warehouse figure traces to [Sixth Street's estimate in an a16z interview](https://www.youtube.com/watch?v=1VSE7szTivg). We did not find an auditable inventory in the episode materials. We would need the valuation basis, normal inventory in transit and the age of equipment past its planned start. We excluded the estimate from all calculations.

## Do rental prices agree?

We compared the final two complete 14-day blocks common to both sources, **November 25–December 8 and December 9–22**. Each number is the percent change in the arithmetic mean of daily dollars per GPU-hour. The last two columns repeat the comparison for December 9–15 and 16–22. We matched dates and GPU families. The underlying contracts, configurations and providers can differ.

| Family | Ornn 14 days | Silicon Data 14 days | Ornn 7 days | Silicon Data 7 days |
|---|---:|---:|---:|---:|
| A100 | −7.23% | +3.11% | −2.59% | +0.24% |
| H100 | −8.92% | +2.01% | −7.02% | +0.04% |
| H200 | −16.49% | +0.95% | −15.68% | +0.08% |
| B200 | −8.67% | +2.47% | −5.63% | −0.96% |
| B300 | −2.15% | +7.84% | −4.20% | −0.49% |

[Ornn](https://data.ornn.com/methodology) measures active on-demand rentals from contributors and uses transaction weights and outlier limits. The [public daily history](https://data.ornn.com/markets/b300) supplies settlements. [Silicon Data](https://www.silicondata.com/products/silicon-index/methodology) standardizes different rental terms, including reserved and interruptible arrangements, and weights providers. We used its [dated table](https://www.silicondata.com/products/silicon-index/b300) for each neo-cloud series, ignoring summary badges. Ornn specifies SXM4 for A100 and SXM for H100. We cannot verify identical coverage or disjoint samples. The two panels do not provide a clean estimate of the effect of contract length.

**The direction depends on what is measured.** The two-week changes disagree in all five families. Both B-series weekly comparisons point down. For a longer view we split [all six public Ornn histories](https://data.ornn.com/index.md) into three 30-day blocks. From October 24–November 22 to November 23–December 22, all six means and medians fell. Only B300 finished below its mean from September 24–October 23. Its three means were $12.30, $11.84 and $10.64. Its latest mean was lower than the preceding mean at every window width from 7 through 45 days with the same end date. These comparisons overlap. They are not independent trials.

## How much extra work would offset a lower price?

Suppose an operator sells B300 hours at each day's Ornn settlement and has a constant daily limit of 100 sellable GPU-hours. Treat every quantity up to that limit as feasible, a deliberately favorable assumption. This example excludes fixed-price commitments, costs and downtime.

If the operator billed 90 hours each day in the prior 30 days, gross receipts were $31,961.70. Even selling all 100 hours every day in the next window yields at most $31,915.00. Holding gross receipts flat would require **11.27% more hours per day** for a constant sales schedule. The threshold for prior uniform occupancy is **89.87%**. This says nothing about actual occupancy, margins or average prices on existing contracts.

[`Studies.DataCenters.spot_revenue_iff`](../../proofs/Studies/GpuRentals.lean) proves that with nonnegative daily prices and a common nonnegative limit, some feasible sales schedule reaches a receipts target exactly when the target is at most the daily limit times the sum of prices. This also covers concentrating sales on expensive days. [The numerical check](../../proofs/CheckRentals.lean) reads the 30-day sums of 35,513 and 31,915 cents per daily GPU-hour from the [results](rental-results.json). The theorem survives a change of index. The numerical conclusion may change.

## What changes in the 2027 outlook

Keep the [23.5 GW US forecast](construction.md) on its original definition. It counts an entire facility's rating once it qualifies as operating, including conventional computing and cooling. It cannot establish how quickly tenants fill a building or how much reliable capacity is free at a local peak. Repeating the [best historical change at 143 gas plants](power-gate.md) covered a flat modeled increment in just three of ten comparable months. Even those months lack a local hourly test.

The larger exposure is how fast earlier openings fill. In the [one-year ramp scenario](construction-results.json), 79.91 of 103.67 TWh of incremental 2027 demand comes from earlier openings. Keeping the same opening dates and varying mature electrical draw from 80% to 50% changes the modeled increment from 103.67 to 64.80 TWh. Neither percentage is GPU occupancy. The broker observations supply no calibration for either.

[Core Scientific's filing](https://www.sec.gov/Archives/edgar/data/1839341/000183934126000030/core-20260930.htm) reports 1,120 MW leased and 485 MW being billed at September 30. The difference includes future work. It is unsafe to call that 635 MW available or idle. In the other direction, [Axe's powered Georgia cohort](projects.md) completed acceptance and started earning revenue in its target quarter. A gap during installation can close.

## What would change our view

Follow the same machines in the same region and contract class. Record delivered, powered and accepted GPU-hours of capacity, externally paid hours, realized rates and delayed or canceled starts separately. Keep internal use, take-or-pay commitments and actual job time separate.

- **Weak demand** gains support if existing, ready fleets lose paid hours and renewal prices while service quality and available hours hold up. Check for migration to newer GPUs and changes in work per GPU-hour.
- **Delayed deployment** gains support if delivered racks wait past scheduled energization or acceptance while comparable ready fleets keep selling their hours.
- **Expanding supply** can lower rates even as total hours sold rise. Compare a fixed fleet with entrants and keep exits in the record.

## Evidence and replay

The local arXiv abstract search used `reading-04566c8439fd6f69` with `python3 -m papers --json search QUERY --source arxiv --scope abstract --limit 6`. The queries `"GPU rental"`, `"GPU market"` and `"GPU" "underutilization" "cluster"` returned 3, 0 and 8 hits. We inspected up to six recent titles per query. Two abstracts on [benchmark choice](https://arxiv.org/abs/2612.00970) and [missing quotes](https://arxiv.org/abs/2611.17796) motivated the robustness checks. This search does not cover the current broker inventory or paid hours.

[Replay instructions](README.md#gpu-market-replay) · [Listing counts](gpu-market-results.json) · [Matched weeks](rental-comparison.json) · [Longer windows](rental-results.json) · [Evidence links](../../frontier/lineage/gpu-market.json)
