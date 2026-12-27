# A manufacturer using AI may be writing advertisements

**US manufacturers reported much more use in sales than in production, sourcing and quality combined, even if those three groups never overlapped.** That tells us where firms said yes. It leaves open how many physical units an AI system makes, what happens in firms saying they do not know, and whether a small number of large users produces most output.

[Study and checks](firms.md#checks) · [Survey estimates](firm-outcomes.json) · [Source ledger](firm-evidence.json) · [The manufacturing model](fleets.md)

## One denominator at a time

Use sector 31 of the [Census BTOS AI supplement](https://www.census.gov/hfp/btos/downloads/AI_Supplement_Table_2026.xlsx), fielded [17 November 2025 through 8 February 2026](https://www.census.gov/newsroom/press-releases/2026/btos-may-21.html) across six panels. The [functions question](https://www.census.gov/hfp/btos/downloads/BTOS%20Core%20and%20AI%20Content.pdf#page=6) asks about the preceding six months. Windows differ across respondents. Scope 1 represents all companies in the survey universe. The [sector response file](https://www.census.gov/hfp/btos/downloads/AI26_URR.xlsx) gives a rounded count of 8,200 and a 19% unweighted response rate. These are survey estimates with weights and possible response bias.

| Reported use, all manufacturers | Yes | Standard error of yes, points | Unsure |
|---|---:|---:|---:|
| Sales and marketing | 12.8% | 0.45 | 7.0% |
| Production of goods | 2.2% | 0.17 | 5.7% |
| Sourcing, supply chains and purchasing | 3.4% | 0.15 | 6.9% |
| Quality management and control | 2.3% | 0.14 | 6.2% |

Call the last three a group. This is a declared selection. It misses AI in design or maintenance and includes uses such as writing purchase orders. The share saying yes to at least one lies between **3.4% and 7.9%** on the published marginals. Nesting the two smaller groups inside sourcing attains the lower end. Disjoint groups attain the upper. Every intermediate value is possible. The share saying yes to all three can be anywhere from zero to 2.2%.

At least 4.9% said yes to sales without saying yes to any of the three. Even a half-tenth of rounding on each of the four numbers leaves 4.7 points. This argument assumes the rounded estimates fit a common population. It addresses overlap and rounding only. Reclassifying all uncertain answers on the three as actual use raises the ceiling to **26.7%**. Sampling and nonresponse could also change the order.

The same survey's two-week use in any function was 12.4%. The six-month measure of employees using generative AI was 18.9%. Among AI users (scope 2), 43.8% reported enhancing a task, 7.5% taking over a previously human task and 9.6% introducing a new task. The answers can overlap. Some 12.3% reported developing new workflows, 7.6% purchasing cloud services and 6.4% purchasing computation or specialized equipment. On the [employment question](https://www.census.gov/hfp/btos/downloads/BTOS%20Core%20and%20AI%20Content.pdf#page=7), 1.7% reported an increase, 1.1% a decrease and 97.1% no change. These answers contain neither headcounts nor counterfactual employment.

[Bonney and coauthors](https://www2.census.gov/ces/wp/2026/CES-WP-26-25R.pdf#page=3) use the same BTOS source. Their all-industry estimate moves from 18% by firm to 32% when weighting by employment. [Dey and coauthors](https://www2.census.gov/ces/wp/2026/CES-WP-26-61.pdf#page=3) find that their 14 measures of exposure explain only a limited part of actual use. This is a reason to insist on output-weighted evidence before turning firm counts into production shares.

## How much can zero price do directly?

Of all manufacturers, 17.4% expected to use AI within six months, 60.3% answered no and 22.3% were unsure. Of the planned users (scope 5), 15% named production, 24.5% sourcing and 19.5% quality. With consistent conditional weights this gives **4.263–10.266%** of manufacturers planning at least one of these uses. Compare the 3.4–7.9% retrospective interval. Even taking the intentions literally does not identify the direction of change.

Among nonplanners (scope 6), 8.1% cited excessive cost, 26.9% lack of knowledge, 21.9% privacy or security, 10.6% lack of skilled labor and 59.6% inapplicability. Multiple obstacles can coexist. Give price the benefit of the doubt and let it solve every cost a respondent had in mind. Allow only cost-citing nonplanners to switch and leave all other choices fixed. The entry increment spans **0 to 0.603 × 0.081 = 4.8843 percentage points**. The printed precision displays the multiplication, not measurement accuracy. These are intentions, and future adopters need not choose a physical use.

In the owner's stronger thought experiment, the software also learns the operation, repairs failures and creates new uses. That changes the set of firms for whom it is applicable. Keeping the nonprice answers fixed would discard the proposed mechanism. Conversely, free creation can leave expensive execution intact. An informative next experiment randomizes a free license separately from a service that accepts responsibility for a specified physical result. Score accepted units, time in recovery and all service costs. Allow suppliers to select clients and record refusals.

## Reading the Chinese reports

The [September account of the manufacturing monitoring report](https://gxt.fujian.gov.cn/zwgk/xw/hydt/xydt/202609/t20260924_7217771.htm) gives two distinct first-half 2026 figures. My narrow translations of the archived excerpts follow.

| Original wording | Reading |
|---|---|
| 制造业人工智能重点场景应用普及率 | 34.2% reported penetration of AI use in key manufacturing scenarios, up 5.5 points on the previous year |
| 规上制造业企业依托人工智能大模型赋能业务革新 | 10.6% of above-scale manufacturing enterprises using large AI models for business changes |

The first phrase does not give us a usable questionnaire, sampling frame or unit of observation. The [October statistical briefing](https://www.digitalchina.gov.cn/2026/xwzx/szkx/202610/t20261019_5383449.htm) and [December report](https://www.digitalchina.gov.cn/2026/szzg/xyzx/202612/t20261223_5407045.htm) put key-scenario use above one third for above-scale manufacturing. Do not treat the mentions as three observations in a trend. The [National Bureau of Statistics definition](https://www.stats.gov.cn/hd/cjwtjd/202302/t20230207_1902279.html) sets the above-scale industrial threshold at 20 million yuan in annual principal business revenue for industrial legal entities. That is different from the US employment classes. We could not recover the underlying monitoring tables. Neither political reporting nor an official publication independently verifies the measured outcomes.

## How much comparability would suffice?

Suppose a reported Chinese rate R actually counts firms, a fraction d of a desired common population is covered, and a fraction f of the counted users qualifies under the US three-function definition. Give all uncovered firms zero qualifying use for this lower bound. Then d × f × R is the contribution we can guarantee. An upper limit on another country's rate is exceeded only when the guaranteed contribution is larger. Using a common time window and comparable firm weights is an additional assumption.

| Hypothetical input R | Required d × f for a guarantee above 7.9% | Above 26.7% |
|---|---:|---:|
| 34.2% | >23.10% | >78.07% |
| 10.6% | >74.53% | Impossible on this lower bound |

Those are thresholds on missing evidence. Neither factor is known and the first measure might not count firms at all. A failure to clear this threshold alone cannot establish a US advantage. A matched output-weighted measure of operating plants with the same use, downtime and survey period would be far more discriminating.

## What is proved

[PanelEvidence.union_bounds](../../proofs/ResearchLab/Economics/PanelEvidence.lean) uses seven nonnegative cells for the nonempty response patterns on a common base. [ShopFloor](../../proofs/Studies/ShopFloor.lean) proves `floor` and constructs the whole feasible range in `every`. Its `audit`, `planning`, `price` and `bridge` verify the integer arithmetic, participation restriction and sufficient cutoffs. Units are hundredths of percentage points except products before rescaling. [Checks](firms.md#checks) compare the five application rows to the saved estimates. No production or conflict outcome has been assumed from a reported use rate.
