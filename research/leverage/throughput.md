# Can a faster equipment supplier make China’s next battery factory productive sooner?

**The faster project can finish later.** At two subsidiaries of CATL, a Chinese battery maker, the group with faster dispatch took **5.55 more months** on average to reach equipment acceptance. At another buyer, Zenergy, an equipment supplier attributed staggered acceptance of 14 machines to insufficient customer orders. Another supplier reported trial production *before* commissioning was complete.

This matters for [the factory replication question](factoryloop.md). A line that makes the equipment, a buyer that can run it and a customer willing to take the batteries are three different constraints. Cheap software could change all three. To tell which changed, follow the same physical order through the system.

Exploratory as of 27 December 2026. Budget of 13 documents, one equipment vendor’s top ten projects in each of three periods, two operating sites with comparable data, and two national top-15 lists. I chose the comparisons after seeing the data. Only the [2027 prediction](#a-test-that-can-fail) concerns a new period.

## An unusually close comparison

[Jiangsu Jiatuo (嘉拓智能), listing inquiry response, PDF pp. 5–10](https://pdf.dfcfw.com/pdf/H2_AN202510091759000306_1.pdf#page=6) gives both sides of the factory gate. 下单至出厂 runs from order to dispatch. 出厂至验收 runs from dispatch to customer acceptance, including the time spent installing, testing, meeting yield requirements and obtaining signatures. The buyer can be waiting for orders, other machinery or its building. The seller can still be resolving faults.

The [CATL 2024 annual report, pp. 6 and 208](https://static.cninfo.com.cn/finalpage/2025-03-15/1222806982.PDF#page=208) places Yichun and Fuding in the same consolidated group. Take every high-speed electrode coater project in Jiatuo’s 2024 top ten with a November 2022 contract. All four were tendered. Their reported revenue amounts differ by less than 0.01%. Amount is a matching variable only. There are no unit counts or engineering specifications for these four rows.

| CATL buyer and filing row | Order to dispatch, months | Dispatch to acceptance | Sum |
| --- | ---: | ---: | ---: |
| Yichun 7 | 7.37 | 11.40 | 18.77 |
| Yichun 8 | 7.43 | 11.40 | 18.83 |
| Fuding 9 | 7.27 | 17.60 | 24.87 |
| Fuding 10 | 5.33 | 18.50 | 23.83 |

All four cross-site comparisons reverse. The post-dispatch difference of 6.65 months more than absorbs Fuding’s 1.10-month advantage. Excluding row 10 to match the amount exactly raises the total gap from 5.55 to 6.07 months. Jiatuo says the Yichun installations needed little debugging. It gives no equivalent diagnosis for these two Fuding rows.

**Which intervention would be worth more?** To match Yichun’s 18.80 months while holding the other interval fixed, Fuding would need to eliminate 88.1% of its first interval or 30.7% of its second. If the buyer has a fixed acceptance date, earlier dispatch could merely extend the second interval. If controls or process recipes fix a failing yield test, software can shorten that second interval too. We cannot infer the return to either investment without its cost and the dates of passing production trials.

### Try to break the match

Extract all 30 projects before dropping three other equipment projects. Compare every pair of coaters in the same recognition period with the same contract month and a reported revenue ratio no larger than 1.001. Five pairs reverse, two agree and two tie. Four reversals reuse the CATL rows. The fifth occurs between two projects for Hubei EVE Power, rows 5 and 6 on p. 6. These are dependent comparisons. Contract month does not identify order day.

| Revenue recognized | Selected coater projects | Longer after dispatch | All coaters, mean months before / after dispatch | Total reported |
| --- | ---: | ---: | ---: | ---: |
| 2023 | 9 | 8 | 6.51 / 13.16 | 19.67 |
| 2024 | 8 | 8 | 7.38 / 17.02 | 24.41 |
| Jan–Feb 2025 | 10 | 10 | 6.94 / 18.56 | 25.49 |

[Jiatuo, p. 9](https://pdf.dfcfw.com/pdf/H2_AN202510091759000306_1.pdf#page=9) weights the last two columns by machine count, unlike our project counts. Independently rounded stages can differ from the reported total by 0.01 month. Of the 5.82-month increase in the reported total, 5.40 months came after dispatch. Six of the last ten projects spent more time after dispatch alone than the 2023 all-machine average for the entire job.

**The selection problem is severe.** These periods group signed-off business. A batch of older projects moving through acceptance can *raise* observed duration just as the production problem clears. Open orders are missing, the last period spans two months and the vendor discloses 16 cancelled machines on [p. 92](https://pdf.dfcfw.com/pdf/H2_AN202510091759000306_1.pdf#page=92). A change in customer mix or payment timing can move these figures without a change in factory performance. We need all orders by order date, including censored and cancelled ones, to estimate an order’s expected wait.

## What a signature misses

The [Zenergy prospectus, p. 46](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0403/2025040300013.pdf#page=46) records the July 2024 conversion of Jiangsu Zenergy Battery Technology Company Limited. The earlier buyer 江苏正力新能电池技术有限公司 and later 江苏正力新能电池技术股份有限公司 identify the same customer. The links below stop at the legal entity. No serial number ties either batch to a particular plant’s output.

- [Jiatuo, pp. 5 and 10](https://pdf.dfcfw.com/pdf/H2_AN202510091759000306_1.pdf#page=10) reports two May 2022 coater projects at 25.80 months after dispatch. Its explanation for row 7 specifically describes 14 machines accepted in batches beginning in the second half of 2024 because of limited customer orders. Even instantaneous manufacture would leave more than 19.67 months if that second interval stayed fixed. Separately, [pp. 89–91](https://pdf.dfcfw.com/pdf/H2_AN202510091759000306_1.pdf#page=89) show partial acceptance and long commissioning for several Zenergy projects. Avoid double counting them.
- [Honggong’s accountant response, 8-2-2-51 onward, search 江苏正力258项目](https://vip.stock.finance.sina.com.cn/corp/view/vCB_AllBulletinDetail.php?id=9544296&stockid=301662) dates a mixer and slurry system from dispatch on 5 October 2022 through commissioning on 7 April and acceptance on 31 May 2023. The supplier describes trial production during commissioning. It cites a factory launch event on 9 May, 22 days before sign-off. A ceremony cannot establish commercial output. The measured 184 and 54 days are accounting intervals with overlapping physical work.

A useful observation would timestamp first conforming cells, first customer-paid shipment and the signature separately. If conforming units shipped for months before sign-off, a shorter acceptance process could free the supplier’s cash while adding zero batteries.

## Give the forecast actual capacity

The [prospectus, p. 290](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0403/2025040300013.pdf#page=290) reports annual standard capacity, production and utilization. Keep the two Changshu cell plants. In 2024 their standard capacities totaled 19.6 GWh and output 12.3. Active design capacity totaled 24.1. The 25.5 headline included 1.4 at Nanjing, where substantial production had ceased in December 2022. Adding 6.2 of packs and modules would count underlying cells twice. Standard capacity uses cell energy, standard daily output and operating days. Yinhe’s 6.9 exceeded its 6.4 design number.

Give a simple model the realized standard capacity for the year being predicted and the previous year’s reported utilization. It still misses in both directions.

| Plant and year | Standard capacity, GWh | Prior use | Predicted output | Actual output |
| --- | ---: | ---: | ---: | ---: |
| Changshu Zenergy 2023 | 8.4 | 82.9% | 6.96 | 3.0 |
| Changshu Zenergy 2024 | 12.7 | 36.1% | 4.58 | 7.2 |
| Changshu Yinhe 2023 | 6.1 | 42.6% | 2.60 | 4.0 |
| Changshu Yinhe 2024 | 6.9 | 66.1% | 4.56 | 5.1 |

The two predictions sum to 9.56 then 9.15 GWh. The plants produced 7.0 then 12.3. Each error retains its sign allowing half a last displayed digit in every input or rebuilding utilization from rounded volumes. Mean absolute error was 2.13 GWh per plant-year. Flat output scored 2.30. Adding every extra unit of standard capacity to last year’s output scored **1.48**, despite overpredicting the first Zenergy year by 5 GWh. Four observations cannot select a general forecasting rule.

Management attributes Zenergy’s decline in utilization to expansion and the recovery in part to orders. Its [prospectus, pp. 258–259, 313 and 333](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0403/2025040300013.pdf#page=258) reports best-case line conversions of three days for chemistry at fixed dimensions or 50 days for changed dimensions, roughly four months for a facility ramp, and 11–24 months from a vehicle program design win to an order plus about three months to delivery. These clocks overlap. The [2025 interim report, p. 13](https://www.hkexnews.hk/listedco/listconews/sehk/2025/0917/2025091700328.pdf#page=13) says power batteries displaced storage shipments on tight lines. The same buyer can have idle equipment in one period and ration capacity in another.

## The buyer that outgrew its line

Why exclude Nanjing? The [same prospectus, PDF pp. 287–288](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0403/2025040300013.pdf#page=287) gives a direct test of the idea that solving the demand problem would restore output. In 2022 one customer, identified as WM, bought about 91% of Nanjing’s battery output by GWh. Zenergy [stopped deliveries to WM in November](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0403/2025040300013.pdf#page=335) and ceased substantial Nanjing production in December. The sequence suggests a demand shock.

**Keep the customer and the problem survives.** Zenergy says WM had already signaled a move to 227 Ah cells **225 mm wide**. The line could accommodate only widths **below 200 mm**. The disclosure establishes an intention. No order for this product is assumed. Management says it was already considering stopping substantial production. The surviving buyer’s proposed job was physically out of reach of the existing line. Other, narrower jobs were technically possible, but management said switching took too long and cost too much to compete. It also cited poor speed and later used the line mainly for R&D.

These facts change how to build a supply graph. Store compatibility for each *line, product specification and date*. Then ask which compatible orders can still clear the customer’s deadline and price. Faster setup could rescue a narrow-cell job. The wider job needs a hardware change, a different product the buyer accepts or another line. A supplier-level edge from Zenergy to WM would miss that distinction. The account is retrospective and comes from management. An equipment drawing or an accepted 225 mm lot from the unchanged Nanjing line would challenge it.

This reading follows the source chain in [the pinned prospectus record](throughput-files.json). It adds context to the plant exclusions without changing the four plant-year comparisons or the forward forecast.

## Where the extra batteries went

For the first six months of 2025 and 2026 the [Alliance’s June 2025 tables, pp. 18 and 28](https://file.jgvogel.cn/125/upload/resources/file/610289.pdf#page=28) and [July 2026 industry transcription](https://finance.sina.com.cn/roll/2026-07-16/doc-inihyywa1387498.shtml) give 299.6 and 335.6 GWh installed domestically. The 2025 firm table averages attributions for vehicles with several possible battery suppliers and excludes certain chemistries. The 2026 list is secondary. It even pairs 1.05 GWh with 0.41% at rank 15, which does not reconcile with the headline total. We use physical volumes and test the common names. All market decompositions assume comparable coverage and stable identities.

| Domestic installations | H1 2025, GWh | H1 2026 | Change | Above old volume scaled by market growth |
| --- | ---: | ---: | ---: | ---: |
| CATL | 128.60 | 154.25 | +25.65 | +10.20 |
| BYD | 70.37 | 57.42 | −12.95 | −21.41 |
| Zenergy | 5.95 | 9.06 | +3.11 | +2.40 |
| Market | 299.6 | 335.6 | +36.0 | 0 |

**Only 0.715 GWh of Zenergy’s gain follows from a fixed share.** The other 77.0% is above that benchmark, 76.85–77.18% under rounding alone. Vehicle model mix, coverage, attribution and competing suppliers can all change this fraction. We cannot infer a customer transfer from BYD to Zenergy or an AI effect.

Of 13 names present in both top-15 lists, nine outgrew the market. BYD and SVOLT lost 14.95 GWh between them. The industry's gross gains must therefore be **at least 50.95 GWh** to leave a net 36. The rest of the world does not get an extra 50.95 GWh of installed batteries from this change.

**How little do we need to know about missing firms?** For each common label sum positive shortfalls below old volume times a multiplier. Let that sum be D. Let B be scaled old volume outside these names and N be observed new volume outside them. Total shortfalls lie between D + max(0, B − N) and D + B. The same residual supplier taking both volumes realizes the lower endpoint. Disjoint residual suppliers realize the upper one. These are sharp for the deliberately pooled data, ignoring ranks, unmatched names and other identity clues.

- At multiplier 1, gross contractions span 14.95–27.74 GWh.
- At 335.6 / 299.6, at least 26.51 and at most 40.84 GWh have to move relative to a constant-share allocation. This is an accounting distance between two allocations of the same total. It measures no physical rerouting.

[One report gives both 9.06 and 11.928 GWh](https://finance.sina.com.cn/stock/hkstock/ggscyd/2026-08-11/doc-inimxrnp4290785.shtml), the latter attributed to Gasgoo’s passenger-vehicle comparison. Subtracting either series from company power-battery shipments of 11.13 gives +2.07 or −0.798 GWh. **Neither identifies exports.** Vehicles can use earlier inventory, the lists disagree about scope and attribution, and the [2026 interim report, p. 9](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0929/2026092900630.pdf#page=9) puts indirect exports through vehicles and knock-down kits at around 14% of operating revenue. That share cannot be converted to battery mass or GWh without the mix and prices.

## What automation bought

The prospectus defines over 95% automation in 2024 on major lines by counting machines that run smoothly without intervention. The [2025 annual report, pp. 13 and 20](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0423/2026042302898.pdf#page=13) describes process optimization, visual inspection and scheduling six models on a logistics line. It credits AI alongside scale and other changes for better margins. The [following interim, pp. 21–22](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0929/2026092900630.pdf#page=22) reports a fall in power battery gross margin from 18.3% to 13.6%, citing inputs, prices and ramp. Neither observation isolates automation.

| H1 2025 to H1 2026 | Shipment growth | Per June employee | Per midpoint employee |
| --- | ---: | ---: | ---: |
| EV / power battery | +45.9% | +0.29% | −5.45% |
| All deliveries, company growth rate | +66.1% | +14.20% | +7.66% |

[H1 2025, pp. 8 and 22](https://www.hkexnews.hk/listedco/listconews/sehk/2025/0917/2025091700328.pdf#page=8), [FY 2025, p. 42](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0423/2026042302898.pdf#page=42) and [H1 2026, pp. 9 and 30](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0929/2026092900630.pdf#page=30) supply 7.63 and 11.13 GWh and group headcounts of 4,033 → 5,224 and 6,684 → 7,598. Assume comparable EV and power scopes. H1 2025 specifies full-time staff. A midpoint weights opening and closing equally. For the EV ratio to rise using a common weight on closing employment, that weight must exceed 97.29%. Allowing different hiring times with headcount always between endpoints gives −22.57% to +14.01%.

The group also makes storage products. Using the reported 13.01 GWh and all-product growth implies about 1.68 GWh of the gain outside EV. More GWh per group employee is compatible with changing product mix. Group headcount misses contractor hours, line allocation, capital deepening, rework and changes in inventory. To test labor substitution we need comparable accepted cells per paid hour, including supplier support and a consistent energy rating.

## A numerical hurdle for EUV

[ASML’s 2026 AGM, p. 4](https://ourbrand.asml.com/asset/62929561-d673-4e68-83bb-416891eb51d8/ASML-Report-of-the-AGM-2026.pdf#page=4) describes a Mistral AI example in which wafer-stage failure analysis fell from over ten hours to eight minutes. The example gives no scanner model, incidence, downtime, representative sample or qualification result. [ASML’s April call, p. 3](https://ourbrand.asml.com/asset/8e1f7393-33dd-4737-a436-cfe1b68cc577/2026_04_15-ASML-Transcript-investor-call-Q2-2026.pdf#page=3) gives a useful comparison, an NXE:3800E upgrade adding 10 wafers per hour to reach 230. [Anthony Yen’s IEEE tutorial, p. 30](https://www.ieeesisc.org/tutorials/2025_SISC_Tutorial.pdf#page=30) gives worldwide availability for the broader 0.33 NA EUV fleet of 93.5% in Q4 2024 and 82% in Q4 2019. These are three different observations. The following calculation combines them hypothetically.

Hold yield and productive hours per batch fixed. Assume unconstrained demand, the same interruptions per batch, a binding exposure tool and a rate upgrade with unchanged availability. Saving S calendar ticks from a batch of duration T matches the upgrade when 220 / (T − S) ≥ 230 / T. That requires **S / T ≥ 1/23**.

At 93.5% availability, even abolishing all downtime gives only 6.95% more output. Suppose just one tenth of stopped time is critical analysis and its duration falls from 600 minutes to eight. Output rises **0.65%**. To match the upgrade, at least **67.79% of downtime** must be that kind of analysis. Instantaneous analysis still needs 66.89%. If the count of incidents per calendar period stays fixed instead, the 600-to-eight comparison needs 66.27%. If a replacement part arrives after both diagnoses, that episode saves zero time on the machine.

At 82% availability, the same fixed-work test needs only 24.48%. A less reliable entrant could benefit more **if** it has enough diagnosable incidents, access to the relevant traces and working repairs. A fleet owner could have the opposite advantage through wider field data. For equal yield, one scanner below 215.05 raw wafers per hour cannot equal 230 at 93.5% availability even at perfect uptime. Parallel scanners, different yields, dose, patterning steps and better hardware change that comparison. No Chinese scanner rate is assumed. The [earlier evidence review](factoryloop.md#could-ai-help-chinese-euv) leaves commercial qualification open.

[TimeRecovery](../../proofs/ResearchLab/Economics/TimeRecovery.lean) proves `threshold` for integer batches using cross products. For rates require positive durations. In `parallel`, a common task is followed by a targeted task and another requirement in parallel. The earlier [readiness result](../../proofs/ResearchLab/Economics/DeliveryWindow.lean) reduces savings to the lesser of the cut and the targeted task’s excess duration. `attainable` proves when any such task cut suffices. [Throughput](../../proofs/Studies/Throughput.lean) proves `crossover` and `instant` at 678 and 669 thousandths of downtime, and `late` for the 5.47 + 25.80 coater example in hundredths of a month. The last theorem assumes the second interval stays fixed. Lean checks the implications. The empirical task overlap is unknown.

## A test that can fail

[Zenergy’s plan, p. 11](https://www.hkexnews.hk/listedco/listconews/sehk/2025/0917/2025091700328.pdf#page=11) was 25.5 GWh plus 10 by Q4 2025 and another 15 by end-2026. [Year-end reporting, p. 15](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0423/2026042302898.pdf#page=15) confirms 35.5 and the initial 10 commenced. This meets the year-end quantity without establishing the [October construction date, p. 291](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0403/2025040300013.pdf#page=291). The [2026 interim, p. 16](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0929/2026092900630.pdf#page=16) still described Phase II construction and equipment installation for EV and storage. Treat 50.5 as a scenario. We do not add overlapping proposals or count active annual capacity as a half-year shipment.

**Primary bet for January–June 2027** is 18.51 GWh of all group battery deliveries, scaling H1 2026’s 13.01 by 50.5 / 35.5. Despite its earlier misses, I am testing simple capacity scaling because the company describes an active ramp and strong storage growth. Competing predictions are 13.01 flat and 21.61 repeating the 66.1% growth rate. These endpoints compare the same half-year of consecutive years.

The [frozen protocol](throughput-prediction.json) uses absolute error. The primary prediction wins only **strictly between 15.76 and 20.06 GWh**. No rescaling on news of additional lines or delays. Judge it on the first comparable HKEX interim disclosure, unresolved if absent by 31 December 2027. An accurate shipment forecast cannot validate autonomous replication.

## What would change the conclusion

Measure two generations of a production line against the same accepted product specification and record the external equipment, workers, energy, customer trials and calendar time required by each. For each late job, ask whether a conforming order was waiting, whether the other inputs were ready and whether another buyer lost that equipment slot. Identify the first day of sustained customer-qualified output. An intervention that improves one site by diverting outside crews could leave fleet output unchanged. Follow competing sites and the supplier’s queue.

The [US–China launch study](../constraint-tests/launch.md) shows why a lead measured from one chosen start date can reverse. Here even the ordering of two projects within one corporate group reverses across stages. I would update toward a national advantage if comparable expansion cohorts repeatedly reduced external inputs and time per additional productive line while total accepted output rose. The current data establish none of those effects for one country relative to the other.

## Replay

Run `just verify-throughput` first. [Code](throughput.py), [tests](test_throughput.py), [results](throughput.json), [source ledger](throughput-files.json) and [dependency graph](../../frontier/lineage/throughput.json). In the public tables, each coater record holds filing rank, customer, contract month, recognized revenue in ten-thousand yuan for matching, then both times in hundredths of a month. Installation volumes are in hundredths of GWh. Project and ranking rows are extracted from the archived documents. Smaller tables and selections are transcribed and checked against passages. Page references use PDF indices. Chinese interpretations are ours.

Run `just verify-throughput-data .local` with the 13 private files under `.local/throughput/v1/`. The Honggong HTML was decoded from GB18030 and saved as UTF-8. Run `just verify-proofs` for the formal checks. To score a future disclosure, run `PYTHONPATH=. uv run --locked --offline python research/leverage/throughput.py --deliveries GWH` with the observed number. Keep the outcome and citation separate from the locked prediction.

Local paper search before web review used `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`, both abstract indexes, newest five per query, no date or access filters. Query totals in order were `"production ramp" manufacturing` (1), `"gigafactory" "battery"` (1), `"factory" "ramp-up"` (4), `"lithography" "productivity" EUV` (4), `"EUV" "machine learning" lithography` (9), `"electric vehicle" "learning curve" battery` (0), `"self-replicating" machines capital` (0), `"Chinese" "battery" "manufacturing" capacity` (0), `"battery" "production" "ramp-up"` (2). No reviewed hit supplied the linked commercial timings. Searches of Chinese filings used 正力新能, 验收周期 and 涂布机. An English-only search would miss the most useful supplier evidence.

The [pinned release](../../releases/throughput-v1.json) preserves the prediction before its observation period. Run `just replay throughput-v1 throughput`, `just replay throughput-v1 throughput-data`, `just replay throughput-v1 knowledge` and `just replay throughput-v1 cached-throughput proofs/.lake/packages` with the corresponding archives and compiled mathlib cache.
