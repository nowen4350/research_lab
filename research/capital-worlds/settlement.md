# When would a trade deal survive cheap production?

A producer can be better off after a fourfold improvement and still prefer to sell just half the new capacity. A buyer can afford compensation and still refuse to pay once goods are delivered. In this stripped-down game, verifiable performance changes which arrangements survive.

[Consumption and prices](terms.md) · [Discrete priority](host-slots.md) · [Calculations](service-trade.json) · [Checks](hosts.md#checks)

## Ownership and discretion

Return to the [two-service market](terms.md#competitive-benchmark), elasticity 1/2. Use two **fully specialized** suppliers here. Each country can set national supply, the available amounts are 4 and 1, and each owns a fraction h of the other's industry. They both keep 1−h of their own. First take those rights to be entirely secure. Countries must supply positive quantities. Withheld units earn nothing anywhere.

If the two quantities are x,y the first country's real income is

    2xy[(1−h)y + hx]/(x+y)².

The second exchanges x and y. For h = 0 each wants to sell exactly what the other sells, provided it has enough capacity. Any equal positive supplies up to one are equilibria. That includes outcomes far worse for both than the original one unit each. Cross-ownership can eliminate that particular coordination failure.

For 0 < h < 1/3 the first country's best quantity is the lesser of its capacity and y(1−h)/(1−3h). With reciprocal interests the smaller supplier sells its whole unit in the unique positive equilibrium. This gives two distinct tests.

| What would make the producer agree? | Minimum reciprocal share |
|---|---:|
| Preferring full sale to the pre-improvement world, with equal income accepted | 3/16 = 18.75% |
| Full sale is itself an equilibrium | 3/11 ≈ 27.27% |

At 20% each side benefits from selling all four compared with the old one. Yet the faster producer prefers to supply two. Income then rises for that producer from 0.512 at full sale to 0.5333, while world consumption falls from 1.6 to 1.3333. A small positive right has a large effect on the equilibrium set and a limited effect on the best equilibrium. This distinction depends on strategic quantity coordination.

[Blanchard's working-paper abstract](https://ideas.repec.org/p/ces/ceswps/_1735.html) discusses how foreign ownership may reduce a tariff externality. [Blanchard, Bown and Johnson](https://documents1.worldbank.org/curated/en/130271468186551384/pdf/WPS7536.pdf#page=6) distinguish imported input and value-added links from ownership. Here h is an enforceable share of collections. Buying imported components, using a model written abroad or having a common financial intermediary does not establish such rights.

## Promises that can be broken

Now remove secure foreign claims. Suppose the parties can promise shares a,b of their respective sales proceeds, evaluated at the eventual clearing price. In each period each chooses delivery and whether to pay. Those choices are simultaneous. No one observes the other side's current choice in time to revise their own. No one can commit to returning the other side's payment. All deviations are observed by the next period. The prescribed deliveries are always (4,1). Following any departure, both revert forever to home ownership, no payments, and sales (1,1). That is a credible stage equilibrium, though it is one of many. Normalize each discounted utility stream by 1−d with 0 ≤ d < 1.

The agreed allocations give real incomes (8−8a+32b)/25 and (32−32b+8a)/25. The outside continuation pays half each period. A defector can retain the whole of its own receipts **and** change quantity. If its best one-period real income is D and the agreed income is C, agreement requires

    C ≥ (1−d) D + d/2.

Because a detected deviation ends cooperation, this bound on the first deviation and mutual best responses in the absorbing continuation suffice. We do not require that agreement be immune to joint renegotiation.

[Sauré, p. 4](https://www.snb.ch/public/asset/de/www-snb-ch/publications/research/working-papers/2008/working_paper_2008_12/publications0/working_paper_2008_12.n.pdf#page=4) and [Bagwell and Staiger, p. 5](https://bpb-us-e1.wpmucdn.com/sites.dartmouth.edu/dist/b/2093/files/2019/05/bejeap.2003.3.1.1139.pdf#page=5) give the repeated-game rationale for trading a current gain against future losses. The next numbers are solutions of the stated toy game. A discount factor can reflect patience and the probability that an arrangement persists. It is not a probability of conflict.

## The least patience required

Among all reciprocal revenue promises with rates in [0,1], the smallest weight on the future is **0.341759**. One solution has a = 0 and b = 3√39 / [8(√39+5)] ≈ 0.208259. The scarce supplier remits about a fifth of its receipts. A positive round trip is unnecessary.

| Supplier | Income if both comply | Best income from deviating | Best deviating delivery |
|---|---:|---:|---:|
| Expanded service | 0.58657 | 0.63152 | 1.71385 of 4 |
| Scarce service | 1.01343 | 1.28000 | 1 of 1, retain receipts |

The expanded supplier's best quantity while still receiving b is 1/(1−2b) in the interior. The scarce supplier already uses all of its capacity. At these terms both inequalities bind. For any smaller d the second supplier's refusal to pay at its original quantity forces the net transfer rate b−a/4 below the rate above. The first can then profitably deviate to the same trial quantity 1.71385. This gives a global lower bound without a numerical search over the two rates. The proof uses the exact radical.

## Payment on delivery

Change one information condition. A payment to the expanded producer is now contingent on a verifiable full delivery of four. The scarce producer can still refuse to pay. Failure by the expanded producer automatically cancels its receipt, even before next period's reversion. Keep the same punishment. Only a one-way promise is needed.

The expanded producer's best default is now selling one to receive 0.5. It must get at least 0.18 above its full-sale income of 0.32. The minimum payment is 9/64 of 1.28. The scarce supplier's possible gain of 0.18 from retaining it must be weighed against losing 0.78 each future period relative to the 1.28 defection payoff. The exact condition is d ≥ **3/13 ≈ 0.230769**.

At d = 1/3 no unconditional revenue split works. A verifiable delivery contract does. The comparison assumes verification is free and errorless and that a refusal actually triggers the stated future response. Incorrect declarations, unverifiable quality and delayed detection could erode the gain. In particular, a list price or a short uptime report cannot establish performance of an entire contract.

## What would count against this account

If sellers cannot suppress output or if domestic reuse is profitable, both the possible deviation and the fallback change. In historical bargaining look for who owns actual residual income, where settlement is conditional on a delivered quantity, how soon a breach becomes observable, and whether comparable restrictions were enforced. [Prior threat tests](../material-pressure/coercion.md) caution against assigning reliable political reactions to a cost comparison. No government, sanction or military event has been assigned the probabilities or discount factors above.

## What is proved

[NationalSupply](../../proofs/ResearchLab/Economics/NationalSupply.lean) proves `units`, `difference`, `earlier`, `later`, `choice`, `home` and `reciprocal`. [TradeScale](../../proofs/Studies/TradeScale.lean) checks `twoMargins` and `split`. [RevenuePact](../../proofs/Studies/RevenuePact.lean) proves the payoff identities, equilibrium fallback and exact rate bounds in `values`, `interval`, `interior`, `binding`, `enough`, `slope`, `necessary`, `minimum`, `conditional` and `saving`. These theorems certify the one-deviation inequalities under each observation rule. The repeated-game interpretation is the argument above. [The numerical check](service_trade.py) evaluates at high precision alongside [tests](test_service_trade.py) on alternative quantities. No laboratory result depends on the last displayed decimal.
