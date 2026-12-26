# What does acceptance tell the buyer?

**A supplier can know more than the buyer even if both are honest.** In the [cooling auction](redirect.md#flexibility-at-auction), the preferred order depends on what the supplier learns before committing and which suppliers are willing to sign. These are two different tests. Both use the same [invented bids and regret table](reserve_game.json). A unit of regret is one opening-stock unit of extra cost relative to the best whole-block order for that delay. Lower is better.

## Who can react?

The original simultaneous game lets the adverse side see the probabilities of each order. Now suppose that, independently with probability p, it learns the actual quantity **and can still choose the delay**. Otherwise it must choose one delay for the entire distribution. This is a sensitivity test. A public order after a binding delivery commitment gives no such power.

| Purchase rule | No response to realized order | Always able to respond |
| --- | ---: | ---: |
| Fixed 50,000 | 6,276 | 6,276 |
| Fixed 75,000 | 62,500 | 62,500 |
| Original mixture | 5,703.30 | 11,406.60 |
| Fixed 52,092, if partial awards allowed | 5,230 | 5,230 |

Let x be the probability of 75,000 and 1−x the probability of 50,000. The other three whole orders are dominated by 50,000. The one-month delay is dominated for the adverse side on these two rows. Worst expected regret is

```text
(1−p) max{6276 (1−x), 62500 x} + p [6276 (1−x) + 62500 x].
```

When the order is hidden, the adverse side must pick between punishing the smaller order with no delay and the larger order with a two-month delay. When it sees the order it can do both on different draws. Knowing the published strategy and observing the draw differ.

To the left of the crossing x = 6276 / 68776, the slope is 62500 p − 6276. To the right it is 62500 − 6276 p, always positive. The original mix minimizes regret below **p = 10.0416%**. Above that, order 50,000. At equality any x from zero through the crossing minimizes regret. This cutoff is a property of the example. We have no estimate of p. With reliable partial orders the fixed 52,092 remains optimal because more observation can only increase the adverse side's options and this fixed choice still attains the old bound.

## Who accepts?

Start again with two fixed orders. Assume the first 50,000 slots are reliable. An extra 2,092 costs 5,230 for the period. A signer earns that amount even if the entire increment fails. The buyer learns both failure and delay before choosing opening inventory. A refusal leaves the buyer at 50,000 without an extra payment. This is a separate hypothetical comparison. It keeps the old benchmarks and does not reoptimize every possible contract.

| Outcome | No delay | One month | Two months |
| --- | ---: | ---: | ---: |
| Keep 50,000 | 6,276 | 0 | 0 |
| Pay for 52,092 and receive all | 5,230 | 3,138 | 5,230 |
| Pay for 52,092 and receive 50,000 | 11,506 | 5,230 | 5,230 |

For s signed additions, x of which fail, no delay maximizes regret for either delivery state. Total worst regret is 5,230s + 6,276x. Declined orders cancel in the comparison. The increment strictly improves on keeping 50,000 exactly when **6x < s**. At one failure in six it ties. A refund, backup obligation or discovering failure only after stock is committed changes the calculation.

Suppose 100 suppliers are eligible, 10 would fail this order and 50 sign. Treat these as counts of comparable opportunities, one order each. Even if we know both totals perfectly, the overlap is missing.

| Hypothetical allocation | Failures among 50 signers | Worst regret per signer | Lower regret |
| --- | ---: | ---: | --- |
| Proportional | 5 | 5,857.60 | Add the increment |
| Every potential failure signs | 10 | 6,485.20 | Keep 50,000 |

Those two worlds agree on everything given to the model. An estimated prior based on the whole pool can be exactly right there and still reverse the decision among signers. The missing quantity is the failure rate **conditional on accepting these terms**. Once deliveries are observed the worlds can be distinguished. Failures of non-signers under the same terms generally remain counterfactual.

## What to record

An owner who knows about a barking dog can select an attractive offer without deceiving anyone. That is adverse selection. In a common-value auction, beating other informed bidders can itself convey bad news about resale value. That is the [winner's curse](https://www.nobelprize.org/uploads/2020/09/advanced-economicsciencesprize2020.pdf#page=11). Neither mechanism requires an opponent trying to maximize the buyer's losses. The [iBuyer study](https://www.nber.org/papers/w28252) examines the speed and information tradeoff for home intermediaries. [Zillow's 2021 disclosure](https://www.sec.gov/Archives/edgar/data/1617640/000161764021000085/q32021991.htm) cites unexpected forecast volatility. These sources motivate the audit. They do not identify the cause of individual losses or set a procurement parameter.

For a real test, freeze the entire eligible set before bids. Record who can see the forecast, offer and actual order, when each party is bound, all responses including refusals, and lot-level fulfillment under the exact payment terms. Track what changes after the policy becomes visible. Compare the old policy with the new one at the same budget and eligibility rules. If the pool rate is unknown, leave it unknown. If credible bounds on failures among signers cross one in six, the two-order decision is unresolved under those bounds. A prior alone cannot establish the missing overlap.

The same problem applies to [the mine reserve exercise](../continuity/pooled-reserve.md). National output was scored whether a series received hypothetical coverage or not, subject to 25 missing outcomes. A voluntary insurance offer could attract producers with private warnings. The historical score cannot establish selection under that offer.

Zillow used the [Zestimate as a preliminary offer for some homes](https://zillow.mediaroom.com/2021-02-25-Zillow-Starts-Making-Cash-Offers-For-the-Zestimate), subject to eligibility and accuracy checks. In its [third-quarter 2021 shareholder letter](https://www.sec.gov/Archives/edgar/data/1617640/000161764021000085/exhibit993.htm), the company estimated that about 10% of serious sellers requesting an offer sold to Zillow. In the results section it associated higher third-quarter conversion with paying more than its updated estimates of resale prices. Those two statements cover different windows. They illustrate why acceptance belongs in the analysis. They cannot isolate seller information from changing price forecasts.

The [posterior experiment](posterior.md#supplier-selection) tests how much two different beliefs about selection can still matter after a small random audit.

## Proofs and replay

Run `just verify-award-selection` for the [three exact checks](test_award_selection.py). These read the published auction, check both strategies at five visibility probabilities, rebuild the payment and regret rows, check 5,150 combinations of signed and failed counts, and compare all 11 possible overlaps in the example. Run `just verify-redirect` to regenerate and compare the auction inputs.

Run `just verify-proofs` for [Studies.AwardSelection](../../proofs/Studies/AwardSelection.lean). The definition `worst` takes the maximum over the three total regret columns. The theorems `total` and `cheaper` give the strict threshold for any counts. Using [the feasible table bounds](../../proofs/ResearchLab/Economics/Exposure.lean), `guaranteed` proves that for b potential failures and s signers in the same eligible pool, every admissible overlap strictly favors the increment exactly when 6 min(b,s) < s. The theorem `reversal` supplies the two explicit tables. Lean takes the numerical rows as given. The executable checks verify them separately. The visibility calculation above is algebra with rational checks.

Exploratory analysis after seeing the auction. Abstract search on PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, all dates, limit five per query. `"iBuyers" "adverse selection"` returned zero, `"winner's curse" "bidding"` four and `"selective labels" "decision"` thirteen. No inspected abstract supplied a supplier failure or observation rate. The housing study came from an external search.
