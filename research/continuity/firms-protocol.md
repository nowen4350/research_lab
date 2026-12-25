# Does persistent concentration extend to other firms in the sector?

**Prediction.** Pairs with few recipients in both periods tend to sit in manufacturing industries with fewer US employer firms.

We know the [pair](pairs-protocol.md) and [backward transfer](transfer-protocol.md) results on persistence and bidding. We have inspected the [2023 Census table](https://www.census.gov/data/datasets/2023/econ/susb/2023-susb.html) layout, nationwide totals and enterprise-size labels, plus the heading and first agricultural code of the [crosswalk](https://www.census.gov/naics/concordances/2022_to_2017_NAICS.xlsx). We have not read its six-digit manufacturing counts, matched Census to procurement or selected industries using the results. This is an external measurement comparison. The two procurement comparisons use the **same** Census benchmark.

## Test

Use the same positive procurement actions, October–March windows and product–industry pairs as before. Require ten eligible awards per period, no restriction on offers. Compare one to three recipients in **each** period against more than three in **each** period. Exclude switchers. Keep manufacturing (NAICS beginning 31, 32 or 33), requiring an unchanged six-digit code with a unique match in **both** directions between 2017 and 2022, and one positive 2023 national firm count in Census SUSB (state 00, size 01). A principal-purpose procurement code need not represent the recipient’s own industry.

Form the same six volume bins on first-period award count, dropping bins without both groups. Compare each persistently concentrated pair with every persistently broad pair in the same bin. Award one point for strictly fewer firms, one half for equal numbers and zero otherwise. Average scores per concentrated pair, then across these pairs with equal weight. Pass for strictly above one half on FY2025–26. Fail at or below one half. Leave open if either retained group covers fewer than ten distinct industries. Repeat on FY2023–24 as a sensitivity check only. Report attrition and the possible influence of repeated industry codes.

Separately count sectors with 50 or fewer employers and sectors with a strict majority of firms in enterprises under 20 employees, where the Census subtotal is available. Report how often small-business flags and non-US origin codes via US recipients coincide. No transfer of a sector’s size distribution to any particular firm, no assertion of available substitutes and no assumption of domestic inputs. Publish aggregates only.
