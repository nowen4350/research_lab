# Can a US software improvement reduce foreign access to chips?

**Yes, under a shipment condition that uses prior US deliveries as a denominator.** The same software improvement can also increase sales where physical slack is scarce. If it travels abroad as well, fewer devices can provide the same service. These are conditional effects. The quantities below are invented, and the documents do not identify a binding constraint for a particular application.

## What actually happened

On 13 January 2026 the [Bureau of Industry and Security](https://media.bis.gov/sites/default/files/documents/DoC%20Revises%20License%20Review%20Policy%20for%20Semiconductors%20Exports.pdf) announced case-by-case review for certain sales including H200. In the [January rule, PDF p. 5](https://www.govinfo.gov/content/pkg/FR-2026-01-15/pdf/2026-00789.pdf#page=5), one comparison uses aggregate total processing performance (TPP) of the same specified commodity, shipped to US customers for US end use through the application date. The China or Macau comparison is capped at half that aggregate. The rule separately addresses delays to US customers at normal lead times and diversion of foundry capacity. Scope, approval and other conditions matter. A country-wide compute total or our [estimated accelerator arrivals](../capital-worlds/execution.md) cannot substitute for that denominator.

The company record is a useful check.

- Nvidia reported US licences for limited China sales, Chinese restrictions, a charge related to excess inventory and purchase obligations and use of only part of the authorization. In its [July-quarter filing](https://s201.q4cdn.com/141608511/files/doc_financials/2027/NVDA-2027-Q2-10Q-Final-including-exhibits.pdf#page=27), shipments under the program contributed less than 1% of data center revenue in that quarter.
- In its [October-quarter filing](https://s201.q4cdn.com/141608511/files/content_files/5ee35d28-005e-4c9f-81b8-f84d23cec374.pdf#page=31), the company describes a $0.4 billion H200 charge over nine months. This includes the earlier period. The $2.4 billion figure in the same passage covers China data center **Hopper revenue**, a different measure from units of H200. The company says it absorbed the tariff and announced in November that it had stopped shipping H200 into China. The information is from management. Publicly observed quantities by grade, license, order and receipt remain missing.
- On December 21 the [House roll call](https://clerk.house.gov/Votes/2026382) on S. 6088 was 331–0 with 101 recorded as not voting. The [enrolled text, p. 2](https://www.govinfo.gov/content/pkg/BILLS-119s6088enr/pdf/BILLS-119s6088enr.pdf#page=2) includes a shipment condition with different wording, plus supply and foundry conditions. It also addresses [network access](https://www.govinfo.gov/content/pkg/BILLS-119s6088enr/pdf/BILLS-119s6088enr.pdf#page=4). We retain this as a legislative text, without assuming enactment, implementation, approval or that it duplicates January's units and clock.
- On December 24 [China’s Ministry of Commerce](https://www.mofcom.gov.cn/syxwfb/art/2026/art_8d531b1eee53428a96bc0f47f3cb428d.html) said the relevant Kuala Lumpur arrangements were extended from 10 January to 10 July 2027. The [Foreign Ministry](https://us.china-embassy.gov.cn/chn/lcbt/wjbfyrbt/202612/t20261224_12085866.htm) simultaneously objected to the US chip bill and described effects conditional on implementation. These are our translations. US and Chinese [working procedures](https://www.whitehouse.gov/wp-content/uploads/2026/09/US-China-Board-of-Trade-Working-Procedures.pdf#page=1) separately describe a process to discuss reciprocal tariff changes. The [Chinese account of the eighth round](https://www.mofcom.gov.cn/zcjd/dwmy/art/2026/art_c68e66e26aae44278b2a7f1845857270.html) conditions synchronized implementation on domestic procedures. An agreement on a trade channel can coexist with a dispute on another.

Do not count that package as one concession. Even the [prior magnet mass comparison](../leverage/magnets-protocol.md) remains open. A repeat [May bilateral query](https://comtradeapi.un.org/public/v1/preview/C/M/HS?period=202505&reporterCode=156&cmdCode=850511&flowCode=X&partnerCode=842&includeDesc=true) and [availability request](https://comtradeapi.un.org/public/v1/getDA/C/M/HS?reporterCode=156&period=202501,202502,202503,202504,202505,202506,202507,202508,202509,202510,202511,202512) returned empty lists, and other requests were throttled. The separate [import article series](../leverage/trade.md) cannot fill those cells.

## One homogeneous class

Take one performance per device, no pending prior permissions, no other new users, a common application date and divisible quantities until the [integer order experiment](shifting.md). This is a stylized upper bound inspired by the January document. It is not an interpretation of all applicable rules. Delivery before an application means legitimate prior domestic use. Moving an order on paper conveys no service.

Let S be additional deliverable stock at the start of the horizon. H and E are deliveries to the two destinations before that horizon, and b = H − 2E ≥ 0 is the unused balance in domestic units. Deliver u in the US before the decision and reserve r for later domestic orders. Assume u + r ≤ S. Let x be requested foreign volume. A simplified pair of requirements is

```text
2x ≤ b + u                   counted prior deliveries
x + u + r ≤ S                residual stock after domestic orders
X = min((b+u)/2, S−u−r)      joint upper bound
```

[PriorOrders](../../proofs/ResearchLab/Economics/PriorOrders.lean) proves the two inequalities are equivalent to x ≤ X. The largest bound is (S + b − r)/3 **if** 3u = 2(S − r) − b is feasible. Demand, additional supply restrictions and licensing can only lower shipments. This calculation does not assume one factory, a newly issued licence or a unilateral ability to change quantities in the world.

With S = 120, b = 0 and the same 90 domestic units, shipping 0, 42 or 90 of them early gives export limits 0, 21 or 30 respectively. An opening balance of 18 changes these to 9, 30 and 30. The annual total alone leaves the first answer open.

## Productivity and service

Take 108 early domestic tasks, zero balance and zero late orders. Let z be tasks completed per device after the software change. Assume fixed tasks, the same device and no extra charge to run the improvement. Keep the stock fixed.

| US multiplier | Early US units | Export upper | Foreign service with old software | With same improvement |
|---:|---:|---:|---:|---:|
| 1 | 108 | 12 | 12 | 12 |
| 1.35 | 80 | 40 | 40 | 54 |
| 2 | 54 | 27 | 27 | 54 |
| 3 | 36 | 18 | 18 | 54 |

With domestic tasks D, multiply X by z to get **min((zb + D)/2, zS − D)** after removing fixed late reservations from S. The shared-service ceiling cannot fall with z under these assumptions. Starting at 60 tasks instead yields a constant service ceiling of 30 over all four rows. The general proof is `common_mono`. The [prior robotics comparison](../capital-worlds/execution.md) motivates testing different local adoption rates.

An elastic response matters. If US tasks double exactly when productivity doubles, domestic device use stays constant. If tasks quadruple, use doubles and could exhaust slack. A faster model can also require a new chip class, more memory or tighter response deadlines. Any of these can break the comparison. The [hourly power check](../capital-worlds/power.md) supplies a concrete reason to measure delivered service separately.

## Who knows the order book?

Keep S = 120, b = r = 0. Let early US orders be anywhere from 54 to 108, averaging 80. A binding promise made before seeing the realization can cover at most **12**. With adjustment after observing it, the expected ceiling ranges from **178/9 to 40**, even at that fixed mean.

The line 42 − 5u/18 stays below both constraints on this interval. Mixing 54 and 108 with weights 14/27 and 13/27 attains the lower expectation. A constant 80 attains the upper. [LicenseDemand](../../proofs/Studies/LicenseDemand.lean) proves `promise`, `expected` and `attained` for finite distributions, and verifies the timing and service examples. The [replay](license_demand.py) checks 2,913 one- and two-point distributions on the half-unit grid. None assigns a probability to actual orders.

The fastest refutation would be one matched application, shipment ledger with prior balance, competing domestic orders, approved and accepted volumes, confirmed delivery and service per device. A lower delivery on its own does not reveal which bound was binding.

[Aggregate tables](license_demand.json) · [tests](test_license_demand.py) · [evidence](bargain-evidence.json) · [lineage](../../frontier/lineage/bargain.json)
