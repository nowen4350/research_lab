# What counts as new production?

Two different limits appear in the records. The Navy explicitly described a ramp constraint for Tomahawk. In the ship data there is also a sequence of observed deliveries below earlier plans, even when the industry already had orders. The public evidence supports program-level conclusions. None of these records matches a particular mineral or supplier to a delay.

[Quantities](programs.json) · [Reconstruction](accounting.py) · [What a second source adds](backups.md) · [An order with a visible acceptance stage](antimony.md)

## Tomahawk

The [Navy FY2027 weapons budget, line 2101, exhibit P-40, justification, p. 2 of 15](https://www.secnav.navy.mil/fmc/fmb/Documents/27pres/WPN_Book.pdf#page=96) describes a move from a 600-unit line to a larger one. Its unit is a complete round processed, including recertification. Two successive 12-month delivery windows in the *plan* give the following arithmetic.

| Multi-year procurement window | New Navy | New Army | New foreign sales | All new | Recertified | Combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Year 1 | 260 | 44 | 258 | 562 | 350 | 912 |
| Year 2 | 580 | 138 | 0 | 718 | 350 | 1,068 |

The combined target rises **17.1%**. New builds rise **27.8%**. The Navy attributes the lower first window to ramp limits and describes stable ordering across customers as necessary for the larger rate. A consistent multi-year order can support earlier supplier commitments. The book gives no measured elasticity of throughput to orders.

The FY2027 Navy request for **785** new rounds consists of 205 in the first window plus 580 in the second. Those 205 are already in the 260. The remaining 55, plus 5 Army and 258 foreign, sum to the earlier 318. The last 244 in the first window are 205 Navy and 39 Army. Adding 785 to either row would double-count work. A recertification may restore useful service. Counting it as a newly built round would inflate the second window's new quantity by 48.7%. Net inventory also needs retirements, transfers, consumption and which customer ultimately accepts each round.

The [August 17 issuer release](https://www.rtx.com/news/news-center/2026/08/17/rtxs-raytheon-awarded-seven-year-contract-for-tomahawk-cruise-missiles) compares two first halves, describing roughly a tripling in deliveries. It supplies neither absolute levels nor the new/recertified split in that comparison. The [September 30 Form 10-Q](https://www.sec.gov/Archives/edgar/data/101829/000010182926000031/rtx-20260930.htm) ([filing copy](https://cdn.yahoofinance.com/prod/sec-filings/0000101829/000010182926000031/rtx-20260930.htm), discussion of undefinitized contract actions) describes a seven-year action, an upper value and annual appropriations. A ceiling provides no observed annual count. The [November report of government manufacturing work planned for 2027](https://news.usni.org/2026/11/16/navy-weapons-division-to-make-tomahawk-components-in-2027) is a possible response. Its effect requires accepted output by window.

**What would settle it.** Record comparable, completed windows across the same customers, split into new and recertified deliveries. Confirm new acceptance and on-time share at the higher rate for a second window before calling it sustained. One headline surge or a transfer among customers leaves the question open.

## Ships

[GAO-25-106286, Table 1, printed p. 13](https://www.gao.gov/assets/gao-25-106286.pdf) compares deliveries planned for each fiscal year with what arrived. Transcribed at class level. Each series has four years below plan and one at plan.

| FY | Virginia planned | Delivered | DDG 51 planned | Delivered |
| --- | ---: | ---: | ---: | ---: |
| 2019 | 3 | 1 | 3 | 1 |
| 2020 | 3 | 1 | 4 | 1 |
| 2021 | 2 | 0 | 2 | 1 |
| 2022 | 2 | 2 | 3 | 1 |
| 2023 | 1 | 0 | 3 | 3 |
| Sum | 11 | 4 | 15 | 7 |

Actual quantities were 36% and 47% of summed annual projections. GAO used the FY2019 and FY2020 plans, the latter also for FY2021, a December 2020 plan for FY2022 and the FY2023 plan for that year. Slipped hulls can reappear. Subtraction across plans cannot establish a count of distinct missing hulls, cancellations or a probability of eventual completion.

The [Navy's December 2025 acceptance announcement](https://www.navsea.navy.mil/Media/News/Article-View/Article/4360120/future-uss-idaho-delivered-to-us-navy/) records a second delivery in that calendar year and the 26th co-produced boat. That reconciles with 4 + 6 + 8 + 8 across blocks in [HII's 2025 10-K](https://www.sec.gov/Archives/edgar/data/1501585/000150158526000006/hii-20251231.htm) ([copy](https://cdn.yahoofinance.com/prod/sec-filings/0001501585/000150158526000006/hii-20251231.htm), Item 1). HII describes two capable US firms that share the construction work. [General Dynamics](https://www.sec.gov/Archives/edgar/data/40533/000004053326000006/gd-20251231.htm) ([copy](https://cdn.yahoofinance.com/prod/sec-filings/0000040533/000004053326000006/gd-20251231.htm), Marine Systems) describes partnership on the same program and a 14-boat backlog. Two corporate names do not give two independent production lines. The year's two acceptances do demonstrate that a burst is possible.

The [House committee, H. Rept. 119-715, printed p. 108](https://www.govinfo.gov/content/pkg/CRPT-119hrpt715/pdf/CRPT-119hrpt715.pdf#page=116) put the underlying pace near 1.1 versus a goal of two per year. [GAO-27-109418, pp. 7–8](https://www.gao.gov/assets/gao-27-109418.pdf#page=7) describes an average schedule slip of three years across the first ten in the latest increment, training and retention problems, late heavy industrial inputs and insufficient physical capacity. It also reports an initial improvement in retention at one builder. A common skilled workforce, queue of components, testing and acceptance can all matter. Public observations cannot isolate the marginal effect of fixing any one of them.

**Test for improvement.** Freeze a single plan by hull cohort, compare planned and realized acceptance months and overlapping rolling three-year totals, and keep workforce, rework and supplier timeliness alongside them. Two isolated deliveries in a calendar year could be backlog clearance even if new work still takes longer. For new suppliers, require completed qualification and performance on comparable orders.

## Formal limit

[OrderStatus.mixture](../../proofs/ResearchLab/Economics/OrderStatus.lean) gives all possible new counts if processed units are partitioned exclusively between new and renewed work. With total `N` and renewals in `[l,h]` the interval is `[max(0,N−h),N−l]` when the bounds are consistent. [OrderBook.mixed](../../proofs/Studies/OrderBook.lean) applies the planned 1,068 and 350. A change in the categories or the window invalidates this application. [The numerical check](../../proofs/CheckContinuity.lean) ties the constants to the aggregate. Budget and GAO table cells are manual transcriptions with source locators, separate from the locally archived filing checks.
