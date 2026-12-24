# Can Fujian’s 62% answer a city’s 60% question?

**No city verdict follows from these records.** A provincial report contains a tempting number, and a construction story appeared soon after a planning rule. Checking the geography and project dates disqualifies both shortcuts.

## Which racks count?

[Fujian’s item 2, issued November 21, 2025](https://fgw.fj.gov.cn/ztzl/szfjzt/xzgfxwj/202603/t20260331_7117537.htm) refers to the city, an existing data center in operation at least a year, and overall rack occupancy strictly below 60%. Where those conditions hold the text says generally to stop planning new projects. The [provincial development commission’s July 6, 2026 reply to proposal 20261193](https://fgw.fujian.gov.cn/zwgk/dbwyzs/zxwyta/202607/t20260708_7175502.htm) reports **62%** for the province as of the first quarter. It does not provide the necessary city-specific series or establish that both denominators use identical equipment, inclusion rules and weights.

What does 上架率 count? The [2021 national action plan](https://gxt.fujian.gov.cn/jdhy/zxzcfg/gjzcfg/202107/t20210716_5650046.htm) gives a [glossary, item 4](https://gxt.fujian.gov.cn/jdhy/zxzcfg/gjzcfg/202107/P020210716358617121023.pdf#page=2) describing racks in use divided by all racks. [Fujian’s October 2026 invitation](https://gxt.fujian.gov.cn/zwgk/zfxxgk/fdzdgknr/gzdt/202611/t20261102_7243332.htm) to a voluntary green-facility program includes [item 11 of the national criteria, printed p. 8](https://gxt.fujian.gov.cn/zwgk/zfxxgk/fdzdgknr/gzdt/202611/P020261102419522533572.pdf#page=14). It divides effectively used cabinets by installed cabinets. Space must be fully used and equipment powered and operating. The [ministry inspection manual, notes 2–6](https://wap.miit.gov.cn/cms_files/filemanager/1226211233/attach/20244/bf07f36820754823996a9a40793ed24f.pdf#page=14) also distinguishes physical cabinets from power-equivalent standard racks. The manual was read through a web copy. The archived criteria establish the program definition. None of these documents establishes that the same convention governs item 2.

Give the aggregate every advantage. Suppose it were exact, for the correct date and population, with one equally weighted observation per rack. Imagine a province with two cities of 50 racks each and exactly 62 occupied. Keep the age condition satisfied in both cases.

| Occupied in city A | Occupied elsewhere | Province | Is A below 60%? |
| ---: | ---: | ---: | --- |
| 29 of 50 | 33 of 50 | 62 of 100 | Yes, 58% |
| 30 of 50 | 32 of 50 | 62 of 100 | No, exactly 60% |

### The sharp limit

Write the provincial capacity as `100n`, total occupied racks as `62n` and city capacity as `C`, with `0 < C ≤ 100n`. There are only `38n` empty racks, so the minimum occupied in this city is `max(0, C − 38n)`. The maximum is `min(C, 62n)`. Both can be attained by filling the rest of the province first or last.

[`Studies.PolicySignals.opposite_occupancy`](../../proofs/Studies/PolicySignals.lean#L54) proves that counts on both sides of the test are possible **exactly when the city holds less than 95% of all racks**. At `C = 95n` even placing every empty rack there leaves `57n` occupied out of `95n`, precisely 60%. The 95% is a share of capacity in this hypothetical accounting exercise. It says nothing about the actual size of any Fujian city, the probability of compliance or the utilization of its GPUs. Rounding, different cohorts or alternative weights require fresh bounds.

## Which decision counts?

The provincial [progress-search guidance](https://www.fujian.gov.cn/hdjl/hdjlzsk/sfgw/tzgl/spshba/202402/t20240209_6394909.htm) says a coded project that has not been canceled can be found in a search. Its individual approval result must be checked. Even a complete search of those results could omit cancellations or early proposals without codes.

Consider the Changle airport bonded-zone AI center. Match the Chinese name, developer and location across the following documents.

| Evidence available | What it establishes |
| --- | --- |
| [Fuzhou New Area, June 4, 2025](https://fzxq.fuzhou.gov.cn/xxgk/ghjh/202506/t20250604_5028537.htm) | The posted notice of amended planning conditions discusses a land permit and changes to the floor area ratio. It places a May 22, **2024** approval alongside May 2025 proceedings and a 2025 document number. Leave the exact approval day unresolved. |
| [District land-use register, published August 4](https://www.fzcl.gov.cn/xjwz/zwgk/zfxxgkzdgz/qlyx/qlyxqk/202508/t20250804_5057240.htm) | The July 30, 2025 land-use planning entry 3501002025YG0102511 names the project and developer and gives 33,347 square meters. Do not collapse different permit numbers into a single initial approval. |
| [Construction report, January 22, 2026](https://swt.fujian.gov.cn/xxgk/jgzn/jgcs/zsxdc/tzdt/202601/t20260122_7084250.htm) | The developer describes September 2025 construction and expects operation after acceptance in October 2026. The article provides a target. It cannot verify subsequent commissioning. |

There was planning activity before the November measure. Treating the January story as a new planning decision under the rule would reverse the timeline. This finding does not settle the treatment of a later phase.

## Search and next test

After reading the rule, we looked for official Fujian and municipal records with 上架率 (rack occupancy), 机架 (racks), 数据中心 (data center), 节能审查 (energy review), 不予批准 (approval refused) and the exact Changle project name. We checked provincial sources and ran city searches for Fuzhou, Xiamen and Quanzhou. The five follow-up records illustrate what these searches could recover. No city-level occupancy history paired to both successful and unsuccessful requests was identified in this pass. This is a coverage gap, with no estimate of the rejection rate. Search results and individual project pages are insufficient to certify completeness.

For [the prospective test](game.md#a-test-for-the-lab), obtain the official denominator and timestamp, the full proposal roster including cancellations, the recorded decision and any exception. Separate new planning decisions from permits for earlier plans. If only totals are available, report bounds with the actual weights and rounding interval. Do not score a missing application as refused.

Use `just verify-policy-signals` to [enumerate](test_policy_records.py) all feasible local counts for each city size with 100, 200, …, 1,000 provincial racks. Both verdicts occur in 5,215 of 5,500 synthetic sizes. That fraction depends on the chosen grid. `just verify-proofs` checks the general theorem. The [archived replay](README.md#replay) checks ten files here as part of the larger register. The ministry manual is an unarchived cross-check.
