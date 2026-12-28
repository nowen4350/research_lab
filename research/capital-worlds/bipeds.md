# Can China or the US field 100 million bipedal robots?

**The decisive measurement is how many newly accepted machines are still serving users years later.** Under one demanding scenario a country needs at least **two million new working bipeds in 2030** to reach 100 million in 2040. A higher ultimate production rate moves that checkpoint by more than a factor of twelve. We can prove the cutoff inside the model. The country evidence does not yet establish which path is feasible.

[Results](bipeds.json) · [Model](bipeds.py) · [Lean proof](../../proofs/Studies/Bipeds.lean) · [Evidence](biped-files.json)

## What counts

The goal is 100 million distinct, two-legged mobile robots in service in one country at year end. Count imports at the user site, exclude exports, quadrupeds, wheeled humanoids, factory arms and repeat sales of the same machine. An addition enters after acceptance for a task. For this test it stays available until retirement. The model does not require human-level productivity. Task success, maintenance and downtime would be needed to convert this to labor supplied.

Start with a country's new acceptances in 2026. Count subsequent cohorts from 2027 only. Any earlier survivors are an explicit extra credit. The ten-year rule retires a machine accepted in 2030 before the end of 2040. The [industrial robot study](robot-fleet.md) has a different population. Its stocks and its retirement convention are excluded.

## A deadline we can prove

Assume for this test that each year's accepted additions can at most double, cannot exceed 11 million, and last ten years. The growth limits apply to gross entries into service, including replacements. Retirement is counted separately. Every quantity inside the limits is available.

The fastest path out of **two million in 2030** delivers four million in 2031, eight million in 2032 and eleven million in each of 2033–40. All ten cohorts survive, totaling exactly 100 million. Start one robot short and the best path reaches **99,999,994**. Faster software, trade or new factories can invalidate the limits. These are scenario assumptions, not estimates of the speed of automation.

| Maximum annual growth | Annual ceiling | Least 2030 additions for 2040 | 2040 survivors from a 100,000 start in 2026 |
| --- | ---: | ---: | ---: |
| 50% | 11m | 3,228,071 | 57,430,499 |
| 100% | 11m | 2,000,000 | 97,600,000 |
| 100% | 20m | 158,731 | 162,400,000 |

All rows retain ten cohorts. The last column maximizes the ramp from a common, illustrative starting flow. The third column instead works backward from the goal. At 11 million with doubling, the 2026 minimum is 125,000. Starting at 100,000 produces **100.6 million** cumulative additions but leaves 97.6 million after retirements. At five years even a mature system delivering 11 million a year supports just 55 million. At nine years it supports 99 million. At ten years, any combination of idle capacity, exports, rejected units or other losses exceeding ten million over the decade breaks the target unless another source compensates.

**The 2035 test.** From the same 100,000 starting additions, waive any binding annual ceiling and allow doubling. Nine successive doublings put 51.2 million units into service in 2035 alone. The cumulative sum is 102.2 million. Six surviving cohorts give 100.8 million, five give 99.2 million. Under the 11-million ceiling the nine-year path tops out at 45.6 million. Even starting at full speed, nine years at eleven million give only 99 million before counting any earlier survivors.

## China and Unitree

[Unitree's August 2026 prospectus, PDF pages 145–146](https://static.cninfo.com.cn/finalpage/2026-08-14/1225472621.PDF#page=145) reports **5,716 humanoids produced, 5,511 shipped and 5,215 sold** in 2025. Pending receipts or acceptance help explain the last gap. The differences cover annual flows and cannot be read as a failure rate. The company uses flexible staffing, including outsourced assembly and testing (page 99). It does not assign a fixed design capacity to the then-existing lines.

The more useful document is [Unitree's reply to the exchange, pages 266–268](https://static.sse.com.cn/stock/disclosure/announcement/c/202603/002178_20260320_OE27.pdf#page=267). It identifies limited production and test equipment, inspection pressure after manual work, and leased space that constrains reconfiguration. The project allocates 115,000 units of its 190,000 annual capacity to quadrupeds. The **humanoid** schedule has two construction years followed by 22,600, 45,000 and finally 75,000 units per year. The final prospectus on pages 380–381 describes two years of construction. We treat the earlier mix as a proposed design. We have no verified completion date or sustained yield.

- Sustaining 100 million with a ten-year life takes ten million new units a year on average. At full throughput that is **134 Unitree project equivalents**. At 80% usable output it takes 167. These are scale comparisons granting every humanoid slot to a qualifying biped.
- Starting every project from scratch at the beginning of the same ten-year window gives 517,600 units per project by the deadline, requiring **194 projects**. Keep the original ramp, full mature capacity for six years, no exports and no early losses. The comparison prices the cost of waiting in additional plants.
- [Unitree's G1](https://www.unitree.com/g1/) lists 23–43 joint motors. A 23-motor design puts **2.3 billion motors** in the fleet and needs 230 million per year for new builds at steady replacement, before spares. [R1](https://www.unitree.com/R1/) lists a 20-joint variant. Joint count is design-specific. We have no evidence here that motor capacity is the binding constraint.

[IT Home on August 12](https://www.ithome.com/0/988/851.htm) compares an approximate May G1-only cumulative count of 11,000 with about 18,000 across all bipedal models later. Subtraction gives at most 7,000 additional units at the displayed counts. Earlier production of any other included model lowers that difference. Do not infer a monthly growth rate from this comparison.

[The October ministry briefing](https://www.fuzhou.gov.cn/zgfzzt/sjxw/fzjx/hqzc/202610/t20261023_5385024.htm) reports more than 40,000 complete humanoids produced in China in the first half and expects more than 100,000 for the year. That broad forecast motivated the stress test. It supplies neither a biped count nor a ceiling on domestic acceptance.

## United States and the scale of the bet

[Tesla's April filing, PDF page 9](https://ir.tesla.com/_flysystem/s3/sec/000162828026026551/tsla-20260422-gen.pdf#page=9) describes annual designs of one million in Fremont and eventually ten million in Texas. [The October update, PDF page 9](https://ir.tesla.com/_flysystem/s3/sec/000162828026066738/tsla-20261021-gen.pdf#page=9) reports Fremont in early production and Texas under construction. Neither has a numeric installed capacity in that table. Summing the designs motivates the 11-million scale for either country. It is neither an observed throughput nor a national cap.

[Figure's April 2026 update](https://www.figure.ai/news/ramping-figure-03-production) reports over 350 delivered, a demonstrated hourly cycle and over 80% first-pass yield. Rework may recover units. One serial stream held at that cycle every hour for 365 days yields 8,760 units. The [12,000 annual design](https://www.figure.ai/news/introducing-figure-03) needs parallel capacity or a faster cycle. Even granting the design, ten million a year takes 834 such lines. The [body-shop study](../productive-capacity/robotics.md#who-fixed-the-robot) documents operating hours and the setting. It does not establish a ten-year service life.

## A check against an outside forecast

[Morgan Stanley, May 2025](https://www.morganstanley.com/insights/articles/humanoid-robot-market-5-trillion-by-2050) projects 302.3 million humanoids in use in China and 77.7 million in the US by 2050. If those totals held, China would clear our target with about 33.08% qualifying bipeds. The US would miss even at 100%. That is one forecast for a broader population and a later deadline. At ten-year life, even the broader Chinese number requires 30.23 million accepted units per year on average in 2041–50. Test that manufacturing implication independently.

**What would change our assessment?** Seek serial-number cohorts with domestic acceptances, export destinations, field hours, returns, refurbishment and scrapping. Compare 2030 acceptances to the cutoffs above. Test usable joint sets, end-of-line throughput, rework and maintenance separately. An annual increase above doubling rejects the growth premise. Sustained ceiling changes require a new threshold. A larger installed base with poor uptime would change the economic interpretation.

## Proof and replay

[Studies.Bipeds.live_mono and possible_iff](../../proofs/Studies/Bipeds.lean) reuse [CopyDeadline.optimal](../../proofs/ResearchLab/Economics/CopyDeadline.lean) and [Flow.total](../../proofs/ResearchLab/Economics/Flow.lean). The [earlier line model](../leverage/factoryloop.md#the-cost-of-one-late-kit) bounds copying. Here the doubling constraint is an explicit assumption on annual accepted additions. The same maximizing sequence dominates every admissible path in each year, so it also maximizes the surviving sum. Limits may vary and fall. The proof assumes annual choices do not change later ceilings. The `more_seed` and `checkpoint` theorems establish the exact 2030 boundary. The 50% and factory calculations are separate integer computations.

Run `just verify-bipeds` for [five tests](test_bipeds.py), including exhaustive comparison on 5,103 small calendar, seed and lifetime combinations. Run `just verify-bipeds-data .local` to match 44 passages in eleven private sources from `.local/walkers/v1/`. Use `just verify-proofs` for the theorem audit and [five numerical guards](../../proofs/CheckBipeds.lean).

Exploratory analysis, December 27, 2026 US Central time. Local `lab-papers search` used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, abstract scope, all years, newest first, limit three. `"Unitree" "humanoid" "actuator" manufacturing` returned arXiv:2611.08664, a pushing study. `"humanoid" "mass production" "actuator"` returned zero. At limit four `"humanoid robots" "service life" reliability` returned zero. These misses leave the service assumptions unresolved.

[Release bipeds-v1](../../releases/bipeds-v1.json) pins the eleven source files. Use `just replay bipeds-v1 bipeds`, `just replay bipeds-v1 bipeds-data` or `just replay bipeds-v1 knowledge` to check the tested revision.
