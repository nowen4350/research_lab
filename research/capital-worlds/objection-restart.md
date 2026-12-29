# Could the expressly combined request fit in 2020?

[Study](objection-supply.md) · [Court record](objection-court.md#two-external-checks-on-the-docket-arithmetic) · [Calendar program](objection_restart.py) · [Results](objection-restart.json)

## Two claims with different denominators

In [California Steel, pp. 12–13](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=12), U.S. Steel expressly addresses the combined **425,000 metric tonnes** in the 23 April 2020 Japanese requests. It also describes **eight million metric tonnes** of extra steelmaking capacity beyond internal demand that it could restart quickly. The second figure is almost nineteen times the first. Finding the second difficult to sustain does little to resolve the first.

Check two readings. On one, capacity means a rate available at the level of demand around the objection. On the other it means incremental tonnes during the next year, preserving all output eventually made. Neither equals a verified promise to deliver a particular grade to a customer on specified dates. Internal requirements, deliveries already counted in production, and what was predictable at the time are unknown. These tests use hindsight.

## What ran

Use only the US Flat-Rolled segment. Exclude Europe, Tubular and the new Mini Mill. [The 2020 annual report, PDF pp. 32–33 and 134](https://www.annualreports.com/HostedData/AnnualReportArchive/u/NYSE_X_2020.pdf#page=32) and [2021, PDF pp. 12 and 122](https://www.annualreports.com/HostedData/AnnualReportArchive/u/NYSE_X_2021.pdf#page=122) report capacity, closures and plant output. Great Lakes steelmaking was indefinitely idled in March 2020. The permanent removal of 3.8 million net tons of capability came in December 2021. No output is attributed to Great Lakes after March 2020 here. Allow new production there only through an explicit restart assumption.

| Thousand US net tons | Nominal annual | 2020 produced | 2021 produced |
| --- | ---: | ---: | ---: |
| Gary | 7,500 | 4,675 | 5,664 |
| Great Lakes | 3,800 | 328 | 0 |
| Mon Valley | 2,900 | 2,552 | 2,668 |
| Granite City | 2,800 | 1,758 | 1,549 |
| Flat-Rolled | 17,000 before removal | 9,313 | 9,881 |

The [April 2021 release, p. 3](https://www.ussteel.com/documents/40705/12208174/2021-04-29_United_States_Steel_Corporation_Reports_First_76.pdf/5a644707-4655-44a6-58a3-875a04c159d5?t=1750665876982#page=3), [June 2021 Form 10-Q, Flat-Rolled segment](https://www.sec.gov/Archives/edgar/data/1163302/000116330221000087/x-20210630.htm) and [second-quarter 2020 operating statistics](https://www.sec.gov/Archives/edgar/data/1163302/000116330220000077/ex991er200630.htm) give Q1, Q2 and first-half tonnes. The first two quarters and residual half-years in thousands were 3,148 / 1,468 / 4,697 for 2020 and 2,581 / 2,485 / 4,815 for 2021. The [June 2020 filing, pandemic response](https://www.sec.gov/Archives/edgar/data/1163302/000116330220000082/x-20200630.htm) reports further blast furnace idlings and restarts at Mon Valley in June and Gary in July. Give the other three sites nameplate throughout anyway. This favors extra production. Slab eligibility, yield loss, downstream commitments and transport can only make that comparison less favorable unless one changes the technology, baseline or supplies.

The **trough** rate of 1,468 × 366/91 thousand net tons annualizes to 5.356 Mt of output. Subtracting from converted nameplate gives **6.619 Mt/year** free with Great Lakes idle, **10.066** with full availability. Reaching eight at this rate requires access to at least 40.1% of the Great Lakes rating, assuming every other furnace is available. Production is a proxy here for a demand rate. No restart time can be read off that difference.

## What can fit in a year

For every start April 1 through July 1 inclusive run a separate 365-day experiment. Reserve the reported annual output at each plant and total Q1, Q2 and second half across plants. Allow that production to move within those restrictions. Daily capacity is annual rating divided by 366 in 2020, 365 in 2021. Split each period into days inside and outside the test window. A transportation LP minimizes and maximizes reserved tons inside. It checks site and period balances and a dual bound from the balance prices and box constraints. Add only the post-lag Great Lakes days to the unused amounts, at full rate. Convert net tons at 0.90718474. Numbers below are **Mt of incremental raw steel**.

| Great Lakes assumption | April 1 start | July 1 start | Range over all 92 starts and compatible output placements |
| --- | ---: | ---: | ---: |
| Remains idle | 4.016 | 3.102 | 2.370–4.747 |
| Immediate restart | 7.456 | 6.544 | 5.812–8.188 |
| Restart on day 56 | 6.929 | 6.017 | 5.284–7.661 |
| Restart on day 180 | 5.761 | 4.849 | 4.117–6.493 |

The two boundary dates can be checked without solving anything. Baseline for April is 9,313 − 3,148 + 2,581 = 8,746 thousand net tons. For July it is 9,313 − 4,616 + 5,066 = 9,763. Weight annual ratings by 275/366 + 90/365 or 184/366 + 181/365 respectively. No interval borrows capacity from the rest of either year.

Under immediate restart **only starts April 18–May 17** admit eight, and then only with favorable positioning of the other work. The maximum falls below eight at about 20 days of lag. This precise crossing is fragile to rounding. Spread each feasible plant-period total uniformly and even immediate restart yields at most 7.456 Mt. None of this rejects a statement about a *current rate*, a lower level of internal demand or displaced orders. There is no evidence that a sale would actually have triggered reopening.

## Delivery is the sharper test

Even without Great Lakes, 425,000 t requires **8.95–17.93%** of that year's modeled uncommitted raw capacity across starts and placements. That is the minimum conversion to qualifying extra deliveries if all are due together at year end. With the much harsher assumption that **all** are due by day 56, the no-restart calculation covers them under every compatible positioning of historical output for starts April 1–May 8. At some later starts the minimum is zero. This exercise uses no delivery time in transit.

A different contract calls for 35,417 t monthly for a year. With each plant-period output spread evenly, check every cumulative deadline starting on the four first-of-month dates above. Even the lowest supportable equal quantity is 258,458 t per month, allowing accumulation for later shipment. With arbitrary timing, each opening month could already be full. There is **no strictly positive monthly guarantee**. And the buyer's account of the seller's preferred commercial range of 18,000–36,000 t monthly would allow that call only near the upper end.

The [court, pp. 31–33](https://www.govinfo.gov/content/pkg/USCOURTS-cit-1_21-cv-00015/pdf/USCOURTS-cit-1_21-cv-00015-3.pdf#page=31) addresses much smaller actual purchases, including 82,000 t in the first half of 2020, and evidence the buyer declined to take everything offered. It upheld the 2020 denials. The 14 challenged requests were smaller again. A refusal to sell, refusal to buy and inability to produce can generate the same low observed shipment. A dated offer register with grade, terms, competing calls and acceptance would distinguish them. The model rules out some readings of a very large capacity number while leaving the actual combined order physically plausible.
