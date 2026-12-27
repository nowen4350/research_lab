# Why cheaper future code can first stop and then restart construction

[Capital stocks](repricing.md) · [US and China](investment.md) · [Model](reset.py) · [Exact results](reset.json) · 27 December 2026

**The first effect of a credible technological breakthrough can be fewer orders for the scarce complement.** In this example a buyer pays for the whole installation if software is likely to remain expensive, waits through an intermediate range and orders only the slow part now when nearly free software looks likely. The final user never loses access to the option of buying the old technology. This is a comparative static across beliefs today.

## A contract a buyer could actually refuse

All values are invented, in a single numeraire at two dates. The buyer is risk neutral, knows the probability q of a future software price collapse before ordering, and will see the actual price before a deferred decision. The current supplier knows q, has unit cost 70 and can quote one price for the physical facility. Competition initially sets that price to 70. A later competitive supplier charges 60. The current seller has no later interest. Prices exclude other future operating costs, already deducted from service values.

* Finish today for the facility plus 100 of software. Receive 30 now and 160 next period. The software keeps working without renewal.
* Prepare the facility now. After learning the state, activate at 100 or 0.1. Each state allows abandonment.
* Wait on both. After learning the state, buy both or walk away. Waiting costs 20 of later service from construction delay in addition to the later facility price.

Discount one period by 0.95. Today’s value before facility cost of finishing is D = 30 − 100 + 0.95 × 160 = 82. The value after paying the future software price p is x = 0.95(160 − p). Waiting on the facility costs k = 0.95(60 + 20) = 76 in the state where it is built. The choice set explicitly assumes the software can be purchased later without redoing the slow part. It does not assume that an idle building can run software without the rest of the equipment. A reusable software licence bought today for a later start is weakly dominated here.

| Chance of 99.9% fall | Finish now | Prepare now | Wait | Max price for early facility | Spend today at cost |
|---:|---:|---:|---:|---:|---:|
| 0% | 12 | −13 | 0 | 82 | 170 |
| 26.34% at exact minimum | 12 | 12 | 19.995 | 62.005 | 0 |
| 50% | 12 | 34.4525 | 37.9525 | 66.5 | 0 |
| 100% | 12 | 81.905 | 75.905 | 76 | 70 |

With a continuum of identical buyers facing a common risk, the physical order count can go **one, zero, one** per buyer. If they have different costs or delay penalties, aggregate movement depends on how much weight lies near each boundary. In the middle, some orders move into the next period. At q = 1/2 the facility operates next period in the cheap state only if the buyer waits. Expected physical completions are half the early-build case. A free future price instead of 0.1 leaves the certain-collapse decision unchanged.

## Why the middle survives bargaining

Let M = E[max(x,0)] and W = E[max(x−k,0)]. Prepared capacity yields M less today’s price, and waiting yields W. Therefore

```text
Highest early price the buyer accepts   R = max(D,M) − W
Lead value over waiting alone         M−W = E[min(max(x,0),k)]
Preparing strictly wins iff             M > D and M−W > early price
A price creating two strict gains exists iff R > supplier cost
```

For any finite distribution the second expression caps the premium. The buyer saves time in the states in which that is valuable and can save at most k. When q is small, a greater chance of cheaper future code raises W while the return to a complete system stays fixed. R falls. Once M overtakes D, the price of capital today depends on the capped delay advantage. R now rises with q until it reaches 76.

Here M = 57 + 94.905q and W = 75.905q. The high outside option of waiting makes **every mutually profitable early quote impossible** between q = 2,400/15,181 (15.81%) and 13/19 (68.42%), including the endpoints if gains must be strict. At an endpoint the relevant orders tie at cost. The lowest R is 61,943/999 at q = 5,000/18,981. A seller taking all bargaining power and leaving the buyer indifferent can collect R whenever R exceeds cost, subject to acceptance. A buyer insisting on strict benefit can pay arbitrarily close to R below it. Changing who names the price shifts the rent but leaves the open trading regions the same.

This conclusion relies on a late alternative supplier. If the current seller also owns a share of the later market, losing delayed profit changes its reservation price. A long-term commitment or option may transfer that value back. With cost 60 a strictly profitable early deal is possible at every q. With cost 80 the late resurgence vanishes. With no time lost, the premium cannot exceed 57. These alternatives are decision tests. They identify who must be observed before using the result.

## Why the mean fails

At 50–50 the mean future software price is 50.05. Substituting that price makes preparing worth 34.4525 and waiting only 28.4525. It gives the wrong order. The waiting buyer can reject the project at 100, avoiding 19 of discounted losses in half the cases. Under the actual two possible prices the gain from waiting over preparing is 3.5.

For low and high net values l ≤ k ≤ h, the understatement of the option to wait is exactly the smaller of q(h−k) and (1−q)(k−l). If both states fall on the same side of k this particular error vanishes. Of 1,001 equally spaced beliefs from zero through one, the mean rule picks a losing decision at **526**, every point from 0.159 to 0.684. This is a deterministic count of model disagreements. It estimates no empirical frequency.

## Evidence on timing

[Pindyck’s review](https://web.mit.edu/~rpindyck/www/Papers/IrreverUncertInvestmentJEL1991.pdf#page=1) explains why an irreversible project with a delay option requires a different comparison. [Aïd, Federico, Pham and Villeneuve](https://arxiv.org/abs/1406.0055) analyze time to build with uncertain demand. We use a two-date illustration to isolate a separate fast component and a strategic price. Neither paper establishes these parameter choices.

* **China.** [GDS annual report, PDF p. 10](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0429/2026042905108.pdf#page=10) gives 73,994 m² under construction at year-end 2025, 66.1% precommitted. The [classification, pp. 16–17](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0429/2026042905108.pdf#page=16) places some built shells in future development. Construction begins six months to over two years before delivery. GDS generally builds in one phase and sometimes in several, including timing power activation. The remaining 33.9% by area cannot be called idle or abandoned. The company can be building for a customer who already bought the fast part elsewhere.
* **US.** In its [El Paso announcement](https://about.fb.com/news/2026/07/meta-announces-new-venture-with-blackrock-to-develop-data-center-in-el-paso/?noamp=mobile), Meta describes a 1 GW campus under construction, a four-year initial lease with extension options and declining contingent residual value guarantees with an aggregate threshold around $13bn. That threshold differs from a realized loss or a fixed cancellation fee. It illustrates why apparently short commitments can carry later exposure.

These observations support investigating separate dates. They do not establish a probability of free software, a price elasticity, or a common response across the two countries. A direct test would link site control, power activation, customer commitment, server purchase and first paid workload, including prospective projects that never started. Measure the buyer's expected cost distribution **before** commitment. A sample of opened sites drops the waiting choice.

## What is proved

[StagedCapital](../../proofs/ResearchLab/Economics/StagedCapital.lean) proves `saved`, `cap`, `early`, `shell`, `bargain` and `mean_gap`. The state list can contain arbitrary dependence between delay cost and surplus. For expected values use nonnegative weights summing to one. [Studies.Staging](../../proofs/Studies/Staging.lean) proves `amounts`, `policies`, `minimum`, `seller` and `midpoint` for the exact example. The optional price quote arrives before the state resolves. The [tests](test_reset.py) include 2,520 finite problems with all four state-contingent activation choices and 501 checks of the analytical cutoff. [Replay](repricing.md#checks) includes the source passages and cross-language comparisons.
