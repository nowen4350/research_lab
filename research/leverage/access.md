# Who captures cheaper intelligence when the physical input is scarce?

**The decisive comparison in one bargaining game is the change on the buyer's best alternative.** A supplier can sell more units and earn less rent. Even a supplier with no change in capacity can lose pricing power if software makes another line easier to qualify. Those statements require assumptions about who can set terms. We give two bargaining rules and a real contract that changes the accounting.

This extends [earnings by owner](../constraint-tests/ownership.md) and [the delivery frontier](../delivery-frontier/). The separate question of economic pressure between states requires costs on **both** sides. Compare [Economic Power in International Trade](https://arxiv.org/abs/2607.09990) for a general equilibrium approach. We use neither its estimates nor an assumption that a country acts like one firm.

## A price for access

Pick one indivisible order and one seller who controls a necessary input to route A. Quote one total charge to this buyer alone, settled from proceeds outside the operating budget. The buyer knows its alternatives and accepts ties. The seller knows the buyer's contribution on either path and can refuse to trade. All quantities below are in the same contribution units for the period.

- Let `a` and `b` be buyer contributions before the charge on route A and its best available alternative. Walking away returns zero. The input seller incurs avoidable cost `c` only on sale.
- The highest accepted quote is `a − max(0,b)`. Maximum seller rent is **max(0, a − max(0,b) − c)**. If this is positive the optimizing price is unique. A seller able to abstain never needs to sell at a loss.
- Buyer and seller together receive `max(max(0,b), a−c)`. A transfer changes its allocation once. A new fixed expense `k ≥ 0` is strictly covered by the rent exactly when `a > max(0,b) + c + k`.

[AccessPrice](../../proofs/ResearchLab/Economics/AccessPrice.lean) checks `accepts`, `bound`, `attained`, `unique_sale`, `account` and `entry`. These are optimality statements over **all real quotes**, including a rejected offer. Reverse the proposal right and let the seller accept cost. If the first route can cover cost, the buyer can keep the whole joint amount (`buyer_offer`). A regulated price, long contract, private information or credit limit could change either result.

## Link prices to output

Suppose the incumbent can initially cover cost, which stays fixed. `capture` says rent rises **if and only if** the contribution on A improves by more than the buyer's fallback, including the walkaway option. Three useful cases follow.

1. With a previously viable fallback, the same fixed saving on both paths goes entirely to the buyer (`portable`). Investing in an alternative is worth a sunk expense below the increase in that fallback, even if nobody switches (`invest`).
2. If a saving `s` instead accrues on each accepted unit and both fallback contributions are nonnegative, the ceiling moves by `(q−r)s` for quantities `q,r` at common per-unit value before fixed costs (`variable_saving`).
3. Allow the fixed software fee to use working capital. At unchanged deadlines the added quantity is the smaller of spare timely slots and newly affordable units by [Bilateral.physical](../../proofs/ResearchLab/Economics/Bilateral.lean). Each route gains the fee saving plus its own net margin times that added quantity (`project_gain`). For viable alternatives before and after, substitute these gains into the rent condition (`factory_switch`).

In [Studies.Access](../../proofs/Studies/Access.lean) spend 14 units of working capital, one per item. The fixed fee drops from four to zero. Per-unit contributions already net of variable cost are two on A and one on B. The seller's total avoidable cost is two. Assume all timely output is taken. In every row both could initially make ten, with buyer contribution six, seller rent eight and joint payoff fourteen.

| Timely slots A, B | Feasible units after | Buyer after | Seller after | Joint after |
| --- | --- | ---: | ---: | ---: |
| 14, 11 | 14, 11 | 11 | 15 | 26 |
| 11, 14 | 11, 14 | 14 | 6 | 20 |
| 10, 10 | 10, 10 | 10 | 8 | 18 |

`first`, `second` and `fixed` and the [independent calculator](games.py) give a reversal. In row two A's delivered quantity rises to eleven even as rent falls from eight to six. The buyer can credibly switch. These payoffs exclude the displaced software vendor. The earlier ownership analysis is needed to allocate the other side of the fee.

**Country test.** A deep manufacturing base in China could give a producer the first advantage or a buyer the second. The same applies to a US buyer qualifying a second plant. The country ranking needs ownership of the claims, fiscal transfers, the short-run location of paid inputs and observed alternatives. Customs origin, software replacement cost and a nominal increase in sales cannot sign it.

## Check against a real contract

MP Materials is a test of which fields exist for that comparison. Its [2025 filing, related parties](https://s25.q4cdn.com/570172628/files/doc_financials/2025/q4/MP-Materials-2025-10K-FINAL.pdf#page=109) describes a take-or-pay relationship with Shenghe Resources (Singapore), a subsidiary of Leshan Shenghe, with Shenghe Resources Holding as ultimate parent. MP reports ending sales to China in July 2025 and letting the agreement expire in January 2026. This is evidence for a changed buyer relationship. It cannot measure the rejected bids.

| Reported physical KPI, metric tonnes | 2024 | 2025 | Q3 2025 | Q3 2026 |
| --- | ---: | ---: | ---: | ---: |
| Rare earth concentrate production, REO content | 45,455 | 50,692 | 13,254 | 12,887 |
| Concentrate sales, REO content | 32,703 | 8,922 | — | — |
| Separated NdPr oxide production | 1,294 | 2,599 | 721 | 1,018 |
| Reported NdPr sales, oxide-equivalent | 1,142 | 1,994 | 525 | 1,020 |

[Annual physical table](https://s25.q4cdn.com/570172628/files/doc_financials/2025/q4/MP-Materials-2025-10K-FINAL.pdf#page=53) and [quarterly physical table](https://s25.q4cdn.com/570172628/files/content_files/10Q-MP-Q3-2026-Earnings-FINAL.pdf#page=44). Dashes mark fields omitted from this extraction. Never add stages. More separation can reduce concentrate available for sale. Inventories and conversion time also matter. Separated output rose **41%** year over year in the quarter. The reported **94%** increase in equivalent sales needs two adjustments.

[The KPI footnotes](https://s25.q4cdn.com/570172628/files/content_files/10Q-MP-Q3-2026-Earnings-FINAL.pdf#page=39) include affiliate sales from Q4 2025 and change the metal multiplier from 1.20 to 1.25 in Q1 2026 without recasting earlier quarters. Let `m` be the part of the 1,020 tonnes attributable to metal under the new rule. Let `a` now denote affiliate volume in **old** equivalents. Comparable external volume would be `1020 − m + 0.96m − a`. For every possible mix it beats 525 exactly if `a < 454.2` tonnes, conditional on reported totals taken literally. Admit nearest-tonne rounding at both ends and the conservative strict cutoff is **453.22**. `external_threshold` and `rounded` prove the worst-case comparisons. The conversion alone cannot erase the rise. We lack an affiliate quantity on this basis, so the direction of external deliveries remains open. Larger affiliate volumes need the actual mix.

## Who pays for the alternative?

Under [the price protection terms](https://s25.q4cdn.com/570172628/files/doc_financials/2025/q4/MP-Materials-2025-10K-FINAL.pdf#page=82) and [the subsequent note](https://s25.q4cdn.com/570172628/files/content_files/10Q-MP-Q3-2026-Earnings-FINAL.pdf#page=14), eligible kilograms can be designated once as stockpile, affiliate or third-party sales. A quarterly benchmark below USD 110 per equivalent kg produces a top-up. A 30% share of excess above 110 becomes payable to the government only after full production at the 10X facility. MP records [USD 8.109 million in agreement income](https://s25.q4cdn.com/570172628/files/content_files/10Q-MP-Q3-2026-Earnings-FINAL.pdf#page=45) in Q3 2026. This establishes a real transfer on the accounts. No sales volume is inferred from the dollars.

For one eligible designation let benchmark `p`, floor `f` and upside share `s` give transfer `max(0,f−p) − s max(0,p−f)`. [PriceFloor](../../proofs/ResearchLab/Economics/PriceFloor.lean) proves `covered`, `phase`, `basis` and `parties`. The later benchmark plus transfer is `110 + 0.7 max(0,p−110)`. At 90 the top-up is 20. A sale at 85 then nets 105 before costs. At 130 the transfer changes from zero to −6 between phases (`later`, `example_prices`). The realized sale price can diverge from the benchmark. Include the payer and the transfer cancels in joint accounts. The formula abstracts from eligibility details, timing, financing and the broader investment package.

**What could refute an application?** Match two executable quotes, accepted quantity, dated capacity and the charge before and after a fee change. If seller cost and proposal rights stay fixed, alternatives are genuinely available, and the observed rent rises when its gain is smaller, reject the application. For MP first obtain quarterly external tonnes, affiliate tonnes and conversion mix, then compare support and actual sale prices separately. [Extracted values](filings.json) are reread from PDFs by [filings.py](filings.py). [Replay the checks](README.md).
