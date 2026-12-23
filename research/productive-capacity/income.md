# When the software vendor earns more and its home economy receives less

[Production limits](capital.md) · [Trade evidence](../export-entry/breadth.md) · [Proofs](../../proofs/Studies/Income.lean) · [Checks](test_income.py)

A vendor cuts payroll by 30 and lowers its fee by 20. Its profit rises by **10**. If its owners live at home, half the wage change falls at home and the customer is abroad, combined receipts of the home owners and workers **fall by 5**. The foreign buyer's gain matters to the distribution.

This is an accounting example with invented numbers. The calculation keeps one unit of output, its quality, final receipts and all other payments fixed. It measures the change in income for specified participants over one period. National income, welfare and the market value of capital require additional evidence.

## Follow one payment

A business buys a reusable design, paying the vendor 100. Vendor payroll is 60. After a process change the same work costs 30 in wages. There are no other changing costs, taxes, new entrants or new uses of displaced labor. Give the buyer a budget of 110, one configuration, one acceptance slot and one kit, with a separate constant installation cost of 10. Under [the deadline model](capital.md#work-backward-from-a-target), every design price from 0 through 100 admits exactly one unit as the maximum. Assume it is installed and sold.

All entries below are **changes** relative to the initial arrangement, in common money units. Buyer receipts net of the design bill rise by the fee reduction. Vendor profit is fee less payroll. Each row sums to zero across the first three changes.

| New contract fee | Buyer | Vendor | Workers | Home share | Rest of world |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100, price fixed | 0 | +30 | −30 | +15 | −15 |
| 80, partial reduction | +20 | +10 | −30 | −5 | +5 |
| 40, outside option binds | +60 | −30 | −30 | −45 | +45 |

Let $b,v,w$ be the home shares of buyer profit, vendor profit and wages. Hold those shares fixed at both dates. Let $d$ be the reduction in the fee and $s$ the reduction in the wage bill. The change in the group's receipts is

$$b d + v (s-d) - w s = (b-v)d + (v-w)s.$$

The home group loses exactly when $(v-b)d>(v-w)s$. In the example $b=0$, $v=1$, $w=1/2$, so a fee below 85 produces a loss at home. Vendor profit rises for fees above 70. Those intervals overlap. Equal shares for all three flows make the effect zero for every price. The calculation needs neither optimized behavior nor an elasticity.

The unchanged-output assumption does substantial work. Reemployment, additional orders, compute charges, lower prices to the buyer's customers or a transfer of ownership require extra accounts. The [BEA definition of gross national income](https://www.bea.gov/help/glossary/gross-national-income-gni) covers resident labor and property income across the economy. The two-firm ledger omits the rest. A decline in a vendor's payroll supplies no estimate of overall productivity.

## An optional price model

Why might the fee fall by more than the wage saving? Consider a renewal. A customer can obtain an equivalent design elsewhere at a known **all-in cost** $H$, including migration, testing and downtime. It buys from the incumbent at any quote up to and including $H$. The incumbent can quote any nonnegative amount, incurs avoidable cost $c$ only on a sale and receives zero if it loses the work.

Under that rule, quoting $H$ maximizes the vendor's payoff exactly when $c\leq H$. At $H=40$ and $c=30$ the best quote delivers the last row of the table. The alternative is hypothetical. We have assumed a response rule for the buyer, no bargaining or repeated interaction, a known ceiling and one order. The proof compares all quotes, including those that lose the sale. It does not derive $H$ from the vendor's payroll. Historical development expenditure alone does not determine the customer's alternative.

**Change one assumption.** Suppose the customer leaves at equality. With real-valued prices and $c<H$ there is now **no best quote**. Every accepted quote can be raised halfway toward $H$. Every rejected quote is worse than a sale halfway between $c$ and $H$. With integer quotes and the example's costs, 39 is best. Thus both a tie rule and a price grid matter when making an optimization claim. The accounting identity above survives every case.

## Evidence before adoption

- [Weyl and Fabinger, abstract](https://doi.org/10.1086/670401) distinguish the bearer of a charge from its economic incidence. Their application is tax pass-through. We borrow the question of incidence and derive the accounting here.
- [Farrell and Klemperer, abstract](https://ideas.repec.org/p/nuf/econwp/0607.html) analyze switching costs and lock-in. Migration expenses belong in an alternative's price. The source does not establish a hard acceptance ceiling for software renewals.
- [Acemoglu and Restrepo](https://www.nber.org/papers/w25684) consider displaced tasks and new work. The missing redeployment of labor is a specific limitation of this ledger. [The lab's separate team model](../../proofs/README.md#incentives-across-teams) covers the additional cost of moving work downstream.

The conditional example is ready to test. The pricing rule is a hypothesis. Collect anonymized contract renewals, credible alternative bids and migration costs, payroll by residence, ownership shares, actual volumes and outside work. Fix the dates, product scope and included costs before looking at changes. Compare unchanged-price and outside-option rules on later renewals. A negotiated price below an independently measured viable ceiling challenges the exact pricing rule. An observed new task or outside payment reopens the fixed ledger. Neither observation refutes the algebra.

## Verification

Run `just verify-capital` for the [exact numerical checks](test_income.py), including 648 ownership and price cases. Run `just verify-proofs` with the [pinned compiler](../../proofs/). The [income application](../../proofs/Studies/Income.lean) proves `Studies.Income.one_order`, `domestic_change` and `reversal`. Quantities and the budget in the one-unit feasibility check use integer ticks. The [general library](../../proofs/ResearchLab/Economics/Incidence.lean) uses real money for `ResearchLab.Incidence.difference`, `balance`, `loss_iff`, `ceiling_optimal_iff` and `no_best_strict`. The optimization statements even allow negative quotes, so the maximizing result applies to the stated nonnegative ceiling. The strict-rule improvement witnesses remain nonnegative at nonnegative costs and quotes.

Local search in arXiv `reading-04566c8439fd6f69`, titles and abstracts, searched `"pass-through" "market power"` (four returned, including [2507.12848](https://arxiv.org/abs/2507.12848)), `"intangible capital" "software"` (none) and `"outside option" "monopoly"` (one freight model). Limits 4, 4 and 3 respectively. The economics references above were checked separately. None supplies a country estimate, causal wage change or market structure.
