# Who pays for capacity that prevents a shortage?

**A supplier can make money from a partial fix and lose the market for a complete one.** If the complete fix deters pressure, the shortage premium disappears. A buyer who values that outcome may still want to pay in quiet years. This is a result about incentives under stated rules. The size and even sign of the gain need evidence.

[Prior pressure game](../leverage/pressure.md) · [Actual export policies](refiners.md) · [Capacity requirements](doubling.md) · [Research summary](README.md)

## What can be observed?

The [10 March 2026 Lynas announcement](https://cdn-api.markitdigital.com/apiman-gateway/ASX/asx-research/1.0/file/2924-03066669-6A1315680) separates a firm annual purchase of 5,000 tonnes of neodymium-praseodymium (NdPr) for Japanese industry from a conditional ceiling of 7,200 tonnes. The revised agreement runs to 2038. There is a US$110/kg floor. JARE receives 30% of the upside above US$150/kg, capped at US$10 million per calendar year. The parties review funding and effectiveness annually. For heavy rare earth oxides there is a separate 50% purchase commitment and 75% availability, subject to terms. A percentage of production is exposed to changes in total production.

The [November AGM statement](https://announcements.asx.com.au/asxpdf/20261125/pdf/07713vyzt75p8p.pdf#page=1) reports implementation in March. The [December filing](https://announcements.asx.com.au/asxpdf/20261217/pdf/077z65jxjv5r0s.pdf#page=94) corroborates the term and firm quantity. These all come from the issuer. A [13 March exploration memorandum](https://newsfile.futunn.com/public/NN-PersistNoticeAttachment/7781/20260313/ASX-FTP-6A1316326.PDF#page=1) is expressly nonbinding. A floor on purchased material pays only in certain price states. A capacity fee in the model pays whenever the capacity is built. Neither the price floor times quantity nor the headline tonnage measures the subsidy, additional supply, or political effect. The March announcement is hashed and was read separately. The two later passages are checked offline.

There is also movement on the policy side. China's [24 December announcement](https://www.mofcom.gov.cn/xwfb/xwfyrth/art/2026/art_ea05399281f4491ca83e45098ee11663.html) says arrangements agreed in Kuala Lumpur were extended from 10 January to 10 July 2027. This is our translation of the operative sentence. A [US account quoting Treasury](https://www.supplychaindive.com/news/us-china-extend-trade-truce-by-six-months-as-talks-continue/886770/) gives the same July date. The [earlier ministry statement](https://english.mofcom.gov.cn/News/SpokesmansRemarks/art/2026/art_4008e67a8698401eb4467380ec783ecd.html) describes two months and the [earlier USTR notice](https://ustr.gov/sites/default/files/files/Issue_Areas/Enforcement/Section%20301/USTR%20Sec%20301%20Ships%20FRN%20Further%20Suspension.pdf#page=1) has a specific January expiry. Track the implementing measure, its scope and actual releases separately. A political extension alone is insufficient to assign every transaction a new legal date. The [Korean adjustment rules](refiners.md) show why even an operative export limit can be conditional.

## Move the starting point back one decision

The existing [Relief game](../../proofs/ResearchLab/Economics/Relief.lean) asks when a sender opens a dispute, the receiver changes policy and the sender actually stops. Add two decisions beforehand.

1. The buyer, here the receiver, publicly offers a nonnegative payment conditional on building. It is enforceable, including in peace.
2. A separate supplier builds or declines. It knows the cost and the distribution of states. It enters at break-even.
3. In a stress state the sender sees the investment and decides whether to open the dispute. The receiver chooses whether to maintain support. The sender chooses whether to continue. In a quiet state there is no dispute. All parties anticipate later choices.

In the stress game, ties favor no entry by the sender, retaining support and ending pressure. Let `V₀,V₁` be the receiver's equilibrium payoffs before and after adding capacity. Let `I₁` equal one if pressure would actually continue after the build and zero otherwise. A supplier can earn an incremental premium `P` only in the former case. Cost `C` is net of ordinary business. Both can change with the contract.

Take a hypothetical stress weight `h/T`, with `0 ≤ h ≤ T` and `T > 0`. Scale all expected values by T to use integers. The buyer pays `p ≥ 0` units of its own utility per unit transferred. Supplier and receiver utilities need no common cardinal scale beyond this exchange rate.

- Minimum acceptable scaled payment `F = max(0, T C − h P I₁)`.
- Scaled benefit to the buyer before payment `G = h (V₁ − V₀)`.
- With the stated tie rules a build occurs if `F = 0` or `G > p F`. The buyer can offer exactly F when worthwhile and zero otherwise. A self-financing entrant can build even against the buyer's interest.

Any smaller offer than a positive F fails. Any larger one buys the same decision at weakly greater cost. For a fully deterrent build with positive cost, the stress premium drops out. The receiver instead has to value prevention more than the purchase price. Private information, multiple competing suppliers, budget limits, renegotiation, a premium paid even in peace or a subsidy changing the sender's incentives directly would change this game.

## Same eligibility to build, different incentive to do it

Use illustrative payoffs. The receiver values retaining support at 4, loses 1 on entry either way and loses L more if pressure continues. The sender pays 3 to open, gets 0 for support retained or 6 for withdrawal, and gains an extra u from continuing against support or −1 after withdrawal.

| One option considered at a time | L | u | Outcome if stress occurs | Receiver value |
| --- | ---: | ---: | --- | ---: |
| No build | 7 | 5 | Sender enters, receiver withdraws, pressure stops | −1 |
| Partial | 3 | 4 | Sender enters, receiver holds, pressure continues | 0 |
| Strong | 1 | 2 | Sender stays out, receiver holds | 4 |

At cost 3, premium 4 and price 1, partial capacity finances itself when the stress weight reaches 3/4. Strong capacity never earns that premium, but the buyer funds it when the weight **exceeds 3/5**. At exactly 3/5 the buyer declines on a tie. Both are break-even conditions for constructed payoffs. They contain no estimate of an invasion probability or of any government's utility.

Two reversals expose the assumptions. At cost 6 even the full gain of 5 cannot cover the strong build. And if a concession is worth only 2 to the sender, the original dispute never opens. A self-financing partial fix can now induce continued pressure, reducing the buyer's payoff from 4 to 0 when stress is certain. A weaker physical dependence need not lead to a better strategic outcome.

## What survived checking?

[Reservation](../../proofs/ResearchLab/Economics/Reservation.lean) proves `relief`, `deterred`, `defended`, `supplier_best`, `threshold`, `feasible`, `buyer_best`, `outcome` and `prevention`. [CapacityChoice](../../proofs/Studies/CapacityChoice.lean) proves the examples in `choices`, `revenue`, `cutoff`, `market`, `costly` and `unsolicited`. The premium rule and observability are hypotheses. [CheckTradeStop](../../proofs/CheckTradeStop.lean) ties the three stress payoffs to [investment.json](investment.json). [investment.py](investment.py) uses [the earlier game](../leverage/games.py) and compares closed forms with backward choices for 2,592 pairs and fee enumeration for 8,800 cases. See [replay](README.md#replay).

Test the economics by matching dated purchase commitments to capital spending, qualified output and sales at low prices. A pre-existing line operating at the same rate without a floor would weaken an additional-capacity claim. Profits protected by normal sales would reduce C. To test political relief, record the policy asked for, whether the recipient changed it, the implementing action and observed shipments after compliance. A policy change without credible relief undermines the withdrawal channel. Neither trade shares nor a speech determines these parameters.
