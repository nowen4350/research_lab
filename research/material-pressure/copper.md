# Can a factory reproduce its own copper?

[Mass accounts](copper.json) · [Evidence and translations](copper-evidence.json) · [Code](copper.py) · [Checks](README.md#checks) · [Which companies?](cargo.md)

**A machine can carry the instructions for its successor. It cannot supply all the metal for two successors of the same size.** The size that matters here is kilograms per unit of service. Better control software can reduce that number, extend life, open new sources or make owners want many more machines. Separate these effects before predicting who has leverage.

## The clock inside capital

Suppose additions grow by a factor g per period and material per new unit by h. A cohort retires after L periods and returns fraction r of its input immediately at the required grade. Assume no earlier scrap bank, no interim cannibalization and no other retirements. For a current gross requirement M, the minimum from outside these retirements is

`M × max(0, 1 − r/(gh)^L)`.

This is a material balance. Outside can mean older scrap from other industries, other stocks, or mining. No equilibrium demand curve is assumed. Under perfect collection the pressure from expansion disappears at gh ≤ 1. Continued intensity declines cannot be assumed indefinitely.

Use [S&P Global, figure 38](https://www.spglobal.com/content/dam/spglobal/global-assets/en/special-reports/copper-in-the-age-of-ai/Copper%20in%20the%20Age%20of%20AI_January%202026.pdf) for **one illustrative 8 kg load** and impose 100 million new machines a year to expose scale. No such annual production is assumed likely. The service per machine is held fixed here. The gross load is 800,000 tonnes a year. With constant operating intensity, better scheduling could deliver the same service with fewer machines. The [fleet study](../capital-worlds/fleets.md) shows how installed ages can change even the sign of new orders.

| Annual additions | kg per machine each year | Life | Recovery | Tonnes needed from elsewhere |
|---|---|---:|---:|---:|
| Flat | Flat | 2 | 100% | 0 |
| Double | Flat | 2 | 100% | 600,000 |
| Double | Flat | 2 | 80% | 640,000 |
| Double | Fall 30% | 2 | 100% | 391,837 |
| Double | Halve | 2 | 100% | 0 |
| Double | Flat | 5 | 100% | 775,000 |
| Grow 20% | Flat | 12 | 90% | 719,247 |

A longer lifetime here delays recycling at **fixed new production**. At fixed required service, durability also reduces replacement orders. Changing the denominator changes the experiment. If a machine is software and the only recurring material comes from its host, count the host and its upgrades once.

The [IEA's 2025 range](https://iea.blob.core.windows.net/assets/ef5e9b70-3374-4caa-ba9d-19c72253bfc4/GlobalCriticalMineralsOutlook2025.pdf#page=111) of 250–550 kt of copper in data centres in 2030 equals the gross load of 31.25–68.75 million such machines. The range covers total data centres including power distribution, cooling and networking. Intensities differ by up to a factor of ten. Do not charge that whole range again to incremental AI. For a transparent sensitivity, take 100 kt of uncommitted supply, 150 kt of **additional** compute load and 600 kt outside retirements. The residual is 650 kt. Cutting metal intensity in every cohort by a quarter reduces it to 500 kt. The [18 scenarios](copper.json) vary all three choices. We have no observation of spare deliverable supply at that horizon.

[CapitalInputs](../../proofs/ResearchLab/Economics/CapitalInputs.lean) proves `lifetime` and `replacement` on integers. A lower factor k on embodied mass each period gives a factor k^L across a lifetime even with unequal growth rates. With recovery capped at the retiring mass, k^L times fresh supply is at least (k^L − 1) times current need. [Copper.retirement](../../proofs/Studies/Copper.lean) instantiates factors 4 and 32. The script checks fractional examples separately.

## Whose capacity matters?

The [prior research on recycling](https://pubmed.ncbi.nlm.nih.gov/34145227/) led us to separate input streams. The closest comparable physical accounts are the [ICSG preliminary December 2026 world table](https://icsg.org/wp-content/uploads/Table1.pdf) and [regional table](https://icsg.org/wp-content/uploads/Table2.pdf). Million tonnes of copper in 2025, rounded.

| Geography | Mine | Refined | Refined use |
|---|---:|---:|---:|
| Africa | 4.48 | 3.11 | 0.19 |
| Americas | 10.97 | 3.65 | 2.62 |
| Asia | 4.57 | 17.67 | 21.46 |
| Europe | 2.34 | 3.68 | 3.88 |
| Oceania | 0.83 | 0.46 | unreported here |
| World | 23.19 | 28.58 | 28.15 |

World refinery capacity was 35.65 Mt, mine capacity 28.81 Mt. The two gaps cannot be added. Refineries used both primary feed (23.216 Mt output) and secondary feed (5.359 Mt). The refined balance was +425 kt, +434 kt adjusting Chinese bonded stocks, while reported stocks rose 413 kt. January–October 2026 mine supply was down 88 kt year on year while refined output rose 328 kt and usage rose 223 kt. An [October forecast](https://icsg.org/download/2026-10-14-press-release-icsg-copper-market-forecast-2026-2027/?wpdmdl=9365#page=2) put balances at +419, +104 and +368 kt for 2025–27. Those vintages already differ for 2025.

The [IEA 2026 project comparison](https://iea.blob.core.windows.net/assets/19c60aa0-ee07-4a20-a138-33c967ac5008/GlobalCriticalMineralsOutlook2026.pdf#page=135) describes a 2035 primary supply gap above 25% in its base case. That is a projection with planned projects, substitution and recycling assumptions. See also [p. 137](https://iea.blob.core.windows.net/assets/19c60aa0-ee07-4a20-a138-33c967ac5008/GlobalCriticalMineralsOutlook2026.pdf#page=137) on aluminium and secondary supply and [pp. 202–203](https://iea.blob.core.windows.net/assets/19c60aa0-ee07-4a20-a138-33c967ac5008/GlobalCriticalMineralsOutlook2026.pdf#page=202) on motor inputs. A short-run refined surplus and a longer-run project gap can coexist. Neither establishes that our robot scenario adds to modeled demand.

## China needs feed

[USGS's 2025 estimates](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-copper.pdf#page=2) give 1.8 Mt of domestic mine copper and 14 Mt of refined output. Another [USGS account](https://pubs.usgs.gov/publication/sir20265081/full) puts the world refined share at 48%. A [Chinese government-hosted report](https://price.mofcom.gov.cn/article/tjzx/jskcl/202604/64486.html) has 1,472 万吨 (14.72 Mt) refined. [Minmetals, pp. 8–12](https://mr.minmetals.com.cn/hyyj/cyfx/202602/P020260224504624853141.pdf#page=9) uses 1,341 万吨 (13.41 Mt) electrolytic copper. The span is 1.31 Mt. Definitions, producers covered and vintages require reconciliation. Keep separate numerators.

Give China every tonne of domestic mine output and, implausibly, **all** 5.359 Mt of world secondary refined output. Assume one-for-one usable metal and comparable periods. The minimum feed beyond these two current streams is substantial.

| Refined series | Mt | Floor, Mt | Floor if ≥204,275 t of secondary are elsewhere |
|---|---:|---:|---:|
| Minmetals | 13.41 | 6.251 | 6.455 |
| USGS | 14.00 | 6.841 | 7.045 |
| Chinese report | 14.72 | 7.561 | 7.765 |

The floor includes old stocks, process timing and other streams. It cannot by itself bound imports. The [30.365 Mt imported ore and concentrate figure](https://price.mofcom.gov.cn/article/yjzx/hyzx/hskc/202602/64255.html) measures physical cargo. For contained metal, [Minmetals p. 10](https://mr.minmetals.com.cn/hyyj/cyfx/202602/P020260224504624853141.pdf#page=10) implies around 7.5 Mt from a prior 7 Mt and a roughly 0.5 Mt increase, or 7.63 Mt applying an approximate 80% to 9.54 Mt. Its four estimated feeds (9.54, 2.61, 0.75 and 0.90 Mt) exceed its refined output by 390 kt. Leave that discrepancy open. These figures share underlying statistical sources.

The last column needs a strong extra assumption. [Aurubis reports](https://www.aurubis.com/dam/jcr%3Af6546e7e-fbe9-4eaf-bb41-81f276e14438/Aurubis_Annual%20Report_FY%202024_25.pdf#page=143) 514 and 582 kt of cathodes in its two segments (also [p. 147](https://www.aurubis.com/dam/jcr%3Af6546e7e-fbe9-4eaf-bb41-81f276e14438/Aurubis_Annual%20Report_FY%202024_25.pdf#page=147)) for the fiscal year ending September 2025. Its [45% recycled content](https://www.aurubis.com/dam/jcr%3Af6546e7e-fbe9-4eaf-bb41-81f276e14438/Aurubis_Annual%20Report_FY%202024_25.pdf#page=206) is constructed from input quantities. [The methodology](https://www.aurubis.com/en/dam/jcr%3Ad44c1df0-1b3a-46de-9c9a-f3c39cdf51d9/EN_ESG%20Factbook_2024_25.pdf#page=13) distinguishes recycling measures. If that share maps to ICSG secondary output, allocate all [130 + 152 kt from the first fiscal quarter](https://www.aurubis.com/en/dam/jcr%3A70168858-1578-42ee-bace-b5e684b3af20/Aurubis_Quarterly%20Report_Q1_2024_25_v2.pdf#page=3) to recycled metal in calendar 2024, leaving at least 211.2 kt in 2025. Allowing ±0.5 kt on each reported volume and 0.5 percentage point on the share gives 1,095,000 × 0.445 − 283,000 = 204,275 tonnes. The USGS majority boundary needs strictly more than 159 kt elsewhere, about 77.84% of this conservative amount. Mapping is unverified. The lower output series still misses half even with full mapping.

`feed_floor` and `overlap` underlie [Copper.gaps, calendar and majority](../../proofs/Studies/Copper.lean). A calendar-matched primary/secondary split by plant and change in feed stocks would resolve more than another GDP comparison.

## US stocks need a release path

The [USGS fourth-quarter survey](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/mis-2025-10-12-coppe.pdf#page=2) revises the earlier [estimates](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-copper.pdf#page=1). In 2025 mines yielded 1.05 Mt, ore and concentrate exports contained 365 kt, imports just 126 **tonnes**. [Refineries](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/mis-2025-10-12-coppe.pdf#page=5) made 826 kt from primary and 63.6 kt from secondary material. Use the published rounded total of 889 kt. [Reported refined use](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/mis-2025-10-12-coppe.pdf#page=8) was 1,640 kt. The prior estimates were 850 kt made and 1,700 kt used.

An accounting warning matters. Refined production + imports − exports − stock increase − reported use = 889 + 1,640 − 92.6 − 368 − 1,640 = **428.4 kt unresolved**. [Apparent consumption](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/mis-2025-10-12-coppe.pdf#page=9) uses primary output and 152 kt of old scrap, yielding 2,157.4 kt from rounded inputs against 2,150 kt printed. These are distinct measures. The earlier 57% import reliance figure cannot fill the residual. [Imports](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/mis-2025-10-12-coppe.pdf#page=15) include 883 kt from Chile, 185 kt Canada, 187 kt Congo and 20 tonnes China on the broader refined definition. See [the company and contract test](cargo.md) before inferring control.

[Stocks, table 10](https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/files/mis-2025-10-12-coppe.pdf#page=11) rose from 123 to 491 kt. Summing the first four plant categories gives 37,810 → 37,540 tonnes, partly estimated. COMEX grew 84,700 → 453,000 and US LME fell 525 → 0. Rounded totals differ from component sums. The [CME warrant description](https://www.cmegroup.com/education/courses/introduction-to-base-metals/what-is-the-base-metals-delivery-process?hideAddThisExt=y&hideFooter=y&hideHeader=y&hideRightRail=y) concerns transfer of title. Physical availability requires compatible grade, rights, load-out, transport and allocation.

**Stress, all foreign refined flows stop for 180 days.** Freeze two-way refined trade, maintain the reported domestic refinery rate, require even daily use and grant all plant stocks. A missed production slot is lost. The daily residual is 751,000/365 tonnes. After w full waiting days, accessible COMEX stocks Q can move at up to R tonnes a day. For 0 ≤ w ≤ 180, every deadline can be met exactly when

- w ≤ 18,
- Q ≥ 332,817 whole tonnes (73.47% of recorded COMEX),
- (180 − w)R ≥ 332,817 whole tonnes.

At the last viable start R must reach 2,055 whole tonnes/day. [Copper.threshold, last_day and stock_growth](../../proofs/Studies/Copper.lean) use the general `two_dates` proof. Daily shortages are checked by forward dispatch. Access shares and speeds are scenarios.

| Eligible | Days waiting | Tonnes/day | Unserved tonnes |
|---:|---:|---:|---:|
| 0% | 0 | 0 | 332,816 |
| 50% | 0 | 5,000 | 106,316 |
| 75% | 0 | 1,800 | 8,816 |
| 75% | 0 | 2,500 | 0 |
| 100% | 19 | 3,000 | 1,553 |
| 100% | 30 | 3,000 | 24,186 |

This deliberately severe test isolates timing. A Chinese export stop alone leaves other sources. Scarce scrap, lost refinery inputs or withholding worsen the result. Curtailment, substitution, catch-up shifts, reopening export stocks or unobserved inventories can ease it. Measure actual deliverable stocks and lead times **before** using the threshold in policy. A tonne short of reported use does not identify a dollar loss or the line that closes.
