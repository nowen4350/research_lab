# Can China or the US put five million industrial robots in service?

**China has a historical precedent for the percentage increase required by 2030. Neither country has installed the extra units at that scale.** Holding 2025 regional shares gives about **4.08 million in China and 456,000 in the US** by the end of 2030. The most useful comparison is the requirement for new installations. A machine purchased to replace a retired one absorbs an installation without growing the fleet.

[Software and machine capacity](README.md) · [Earlier fleet reconstruction](fleets.md) · [Calculations](robot-fleet.json) · [Proof](../../proofs/Studies/RobotFleet.lean)

## What must be installed?

Five million is roughly the [entire 2025 world stock of 5,079,078](https://ifr.org/img/worldrobotics/Executive_Summary_WR_2026_-_Industrial_Robots.pdf#page=4). We also ask about one million in the US. These are our scale tests, chosen after seeing the fleet data. Neither is presented as a government target. The unit is an industrial robot at the user location under the [IFR convention](fleets.md#which-counts-can-be-compared). Manufacturer nationality, humanoid capability, hours worked, accepted output and labor displaced are separate questions.

| Machines or installations | China, 5m | US, 1m | US, 5m |
| --- | ---: | ---: | ---: |
| Estimated stock at end 2025 | 2,344,856 | 408,467 | 408,467 |
| Installed in 2025 | 354,226 | 38,428 | 38,428 |
| Still counted in 2030 from earlier years | 1,811,559 | 250,183 | 250,183 |
| Required in 2026–30 | 3,188,441 | 749,817 | 4,749,817 |
| Smallest constant annual pace | 637,689 | 149,964 | 949,964 |
| Mean pace divided by 2025 pace | 1.80 | 3.90 | 24.72 |

Start with the [IFR stock table republished by JARA](https://www.jara.jp/data/dl/Operational_stock_2025.pdf#page=1) and the [lab's installation cohorts](vintage.json). The [IFR method, page 12](https://ifr.org/img/worldrobotics/Sources___Methods_WR_2025_Industrial_Robots.pdf#page=12) counts the last twelve installation years. For 2030 the survivors from today are the 2019–25 cohorts. The three newest counts are exact in this release. Each older chart label has an allowance of ±500. Thus each retained count above has a ±2,000 range, equivalent to ±400 per year. The original reconstruction differs from reported stocks by 703 and 284, within chart resolution. Neither series measures scrapping directly.

Holding 2025 purchases flat gives **3,582,689** and **442,323**. With a 2035 deadline the first two targets instead require constant annual rates of **435,073 and 92,741** over ten years. Even after completing a buildup, keeping five million or one million indefinitely under a constant replacement policy takes 416,667 or 83,334 per year. At twice its 2025 pace the US has a mature twelve-year fleet of just 922,272.

## How much acceleration has actually happened?

For each base year 2014–20, divide mean installations over the next five years by that base year's installations. Compare with the required 2026–30 mean relative to 2025. No forecasts were fitted. The seven windows overlap and include a much smaller early market.

- **China** cleared its 1.80 requirement from 2014, 2015, 2016 and 2019. Its largest multiple was 2.18. The largest absolute increase in mean annual installations was 122,112 above the base year. Today the corresponding requirement is 283,462.
- **US** installations never cleared the 3.90 requirement for one million. The largest multiple was 1.27. The largest increase was 7,000 per year against 111,535 required.

All fourteen comparisons keep their signs when moving each rounded chart value and the required volume adversely. Four of seven is a historical count. No probability of hitting the target follows from it.

## Which targets can coexist?

Use the [IFR September 2026 outlook, slides 22–23](https://ifr.org/downloads/press_docs/Market_Presentation_WR_Press_Conference_2026.pdf#page=22) as a scenario. The table contains thousands of new installations. The outlook stops in 2029. It measures anticipated demand and supplies **no engineering ceiling**. We first ask what fits *if* these volumes are available and cannot be exceeded.

| Installation market | 2026 | 2027 | 2028 | 2029 | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| World | 655 | 711 | 744 | 806 | 2,916 |
| Asia | 508 | 551 | 585 | 640 | 2,284 |
| Americas | 58 | 64 | 59 | 62 | 243 |

**Ordinary allocation.** Give China its 2025 share of Asia (354,226 / 457,315) and the US its share of the Americas (38,428 / 57,044) from the [IFR summary, pages 4–5](https://ifr.org/img/worldrobotics/Executive_Summary_WR_2026_-_Industrial_Robots.pdf#page=4). Repeat 2029 regional volumes in 2030 and round each allocation down. The results are 4,076,421 and 455,645. Four million in China survives chart rounding. A US half-million would require a change. These are illustrative shares. Competitors can bid, buyers can cancel and total supply can expand.

**Maximum priority.** Instead let China take all Asian slots, and the US all American slots, through 2029. Give them a single global pool in 2030, with no other buyers and no delay. How large must that final pool be? Each row counts whole robots. Vary the common retirement age, retaining the corresponding historical cohorts.

| Retention | China to 5m alone | US to 1m alone | Both | Both with no geography in any year |
| --- | ---: | ---: | ---: | ---: |
| 12 years | 904,441 | 506,817 | 1,411,258 | 1,022,258 |
| 15 years | 496,441 | 402,817 | 899,258 | 510,258 |
| 16 years | 427,441 | 374,817 | 802,258 | 413,258 |
| Retain every reported 2025 unit | 371,144 | 348,533 | 719,677 | 330,677 |

**At 15 years each target fits alone in a final pool of 806,000. Together they miss by 93,258.** At 16 years the central calculation fits by just 3,742, and the rounding range of 790,258–814,258 straddles the pool size. At 12 years the joint range is 1,403,258–1,419,258. Bounds vary the four annual labels for each region by ±500 alongside cohort rounding. They omit forecast error. IFR mentions 15 years as a possibility. We added 16 to locate the reversal. Extending the life of retired machines requires actual remaining service, so these rows describe alternative histories.

For the US five-million test, even **zero exits** and every global installation through 2029 would still require **1,675,533** more in 2030. The 806,000 comparison simply repeats the last worldwide outlook number. An expansion above the outlook can overturn the scenario.

## What Lean establishes

For each year give the markets integer limits A and B and a common limit W. A slot expires unused, an installation lasts to the deadline, and deployment now leaves future limits unchanged. Assume every assignment inside those limits is available. There is one decision maker with the whole calendar in hand, no intermediate service promise and no price competition. This is a feasibility test before asking who wins access.

[TwoMarkets.split_iff and schedule_iff](../../proofs/ResearchLab/Economics/TwoMarkets.lean) show that a schedule exists **if and only if** all three tests pass. Orders x and y must fit the sums of min(A,W) and min(B,W) respectively. Their sum must fit the sum of min(A+B,W). Take each minimum **before** adding across years. The constructive split reserves what cannot be covered in the other period. It works for arbitrary whole quantities and any number of years.

[RobotFleet.regional_iff](../../proofs/Studies/RobotFleet.lean) gives the exact joint threshold for any retained stocks and final pool. Each market needs the positive part of its target less survivors and four regional allocations. Add those two deficits. The same file's `global_iff` allows all slots to move and `us_five` proves the US lower bound for every retained count up to its reported stock. The [replay](robot_fleet.py) checks the Lean calendars, targets and opening US bound. It also computes the examples and rounding intervals outside Lean. The proof cannot validate a forecast, compel a seller or certify that any machine is operational.

## What would change the answer?

Obtain the 2026 IFR installation totals and update the remaining requirements one for one. With reliable market counts, subtract actual deployments from each outstanding order and remove that year from the calendar. A regional total above the stated path invalidates that year's cap. A shift from other buyers changes the share case. Separately obtain model-year retirement and refurbishment records. Count newly commissioned robots at the user site once. Compare line acceptance and hours on recently refurbished units. Orders, factory production and shipments each miss a different part of that test.

## Replay

Run `just verify-robot-fleet` from Git for [six tests](test_robot_fleet.py) including 26,244 small orders and calendars. Run `just verify-robot-fleet-data .local` with the 37 documents in `.local/robot-worlds/work` listed in the [earlier ledger](fleet-evidence.json). This rechecks 122 passages and seven chart images plus the two regional totals and two new image digests. Digests protect the reviewed charts. Transcription remains a human judgment. Run `just verify-proofs` for [the axiom checks](../../proofs/CheckRobotFleet.lean).

Exploratory review, 27 December 2026 US Central time. Local `lab-papers search` used both collections, all years, abstract scope, newest first, limit four. PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` returned only arXiv:2605.18935 for `"industrial robots" "operational stock"` and nothing for `"industrial robot" "installations" China`. No independent country retirement data were obtained from those results. The federation tables, slides and association reprint represent one source family.

[Release robot-fleet-v1](../../releases/robot-fleet-v1.json) pins all 37 files. Use `just replay robot-fleet-v1 robot-fleet`, `just replay robot-fleet-v1 robot-fleet-data` or `just replay robot-fleet-v1 knowledge` to check the tested tree.
