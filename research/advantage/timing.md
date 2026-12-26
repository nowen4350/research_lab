# Can a replacement survive until qualification?

[Study guide](README.md) · [What is at stake](power.md#an-order-for-67) · [Observed contract terms](contracts.md) · [Another reason to pay in advance](offers.md)

The economic question is how long an alternative can withstand low prices. The strategic question is whether a rival would find it worthwhile to sustain them. **Shortening qualification alone weakly improves survival.** It can still get harder to finance a replacement when the selling price falls faster than the replacement's costs.

## A sequential game

The incumbent and the beneficiary of a potential later concession act as one player. That is a strong assumption for a company and a government. Relax it by setting the political return to zero. No historical episode is given a motive here.

1. A buyer that values the option at `b` can make a nonnegative, irrevocable cash grant `g` to the entrant. The entrant has cash `B`, no further credit and must operate until qualification. The grant is observed.
2. In each of `L` periods the incumbent can give a discount at a cost `c > 0` relative to normal pricing. The entrant burns `d ≥ 0` during a discount and adds a nonnegative amount to cash at normal prices. It closes permanently only when cash becomes negative.
3. The incumbent earns an incremental prize `V ≥ 0` if the alternative closes before or at the end of the last period. Qualification eliminates the threat. Both outcomes include a common terminal date. No interest, other entry, strategic exit, repricing after qualification or time dependence in the prize. A discount that breaks even is declined. The buyer declines a positive grant on indifference.

This is a finite complete-information game with a passive entrant. Constant costs and a fixed prize make it sufficient to compare feasible prefixes. At any later decision, the same problem starts with the remaining horizon and current buffer. The best achievable profit is unaffected by allowing the incumbent to wait. Other sequences can tie.

## Work backward

If a mixture of prices causes failure, moving all its discounts first removes any intervening cash earnings. It cannot delay the first possible failure. For `d > 0` the fewest periods needed are `floor((B+g)/d)+1`. If that length exceeds the time left or costs at least the prize, the incumbent can do better or tie by charging normal prices. Otherwise the shortest run maximizes the return. No losses can be induced when `d = 0`.

Use integer payment ticks. The most discount periods worth paying for, conditional on closure, and the minimum protective commitment are

`m = min(L, max(0, floor((V−1)/c)))`

`F = max(0, m d − B)`.

With a variable period length, rescale money before subtracting one tick. When `F=0` the alternative is already safe. Otherwise the buyer funds it precisely if `b > F`. A grant below F cannot change the outcome, even though it may postpone failure. Extra money arriving only after the first shortfall comes too late. This model assigns no separate buyer value to an interim discount or a delay.

The formula gives two direct tests. A faster qualification date holding everything else fixed cannot raise F. And `F_new > F_old` exactly when `m_new d_new > B_new + F_old`. A fall of one unit in both price and cost leaves the entrant's margin unchanged. Measure relative costs and the price actually received.

## A reversal and its limits

Use a thirty-year horizon. Treat the years of qualification as the first part. For transparency, assign an incremental commercial prize of 8 on closure, equivalent to one third per year in years 7 through 30. An early qualifier breaks even through year 6. The later [pressure game](power.md#an-order-for-67) contributes a further `3q` to the incumbent on closure and `5q` to the buyer on survival. Here `q` is the weight on a dispute opportunity. Actual pressure depends on the later choices. The example estimates no invasion risk. The baseline is one opportunity. No discounting.

Set `B = 11` and `c = 2`. At `q = 0.7` the maximum profitable run is five years if available. With six years to qualify and annual burn 2, the bill is zero. If qualification falls to five years but burn rises to 3, the bill becomes 4. With three years and the same burn of 3, it returns to zero. These are assumed cash flows.

Hold the five-year case fixed. A full year of discount must be paid for before the next change is possible.

| Weight q | Prize | Profitable years m | Minimum F | Buyer value | Result |
| ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 8 | 3 | 0 | 0 | Safe without funding |
| 0.2 | 8.6 | 4 | 1 | 1 | Declines on tie |
| 0.6 | 9.8 | 4 | 1 | 3 | Funds |
| 0.7 | 10.1 | 5 | 4 | 3.5 | Declines |
| 0.8 | 10.4 | 5 | 4 | 4 | Declines on tie |
| 0.9 | 10.7 | 5 | 4 | 4.5 | Funds |

For `0 ≤ q ≤ 1`, survival occurs exactly at `q = 0`, for `1/5 < q ≤ 2/3`, or for `q > 4/5`. At `2/3` the fifth year would break even. Just above it, the incumbent is willing to commit for another whole year. At 0.7 the unassisted line actually fails after **four** years. A grant of 1 postpones failure to year five. A grant of 4 rules out every profitable path, so the incumbent has no reason to start.

### Time and financing

Allow continuous durations and keep `c,d > 0`. The minimum is now `max(0, min(L,V/c) d − B)`. At the limiting duration, strict profit or failure may be unattainable. Any strictly smaller commitment that leaves a gap admits a duration between the cash and return cutoffs. The continuous expression exceeds the discrete result by at most one period's burn on a uniform grid. Finer calendars need not be nested.

| Commitment time | Minimum at q = 0.6 | Minimum at q = 0.7 |
| --- | ---: | ---: |
| Year | 1 | 4 |
| Quarter | 3.25 | 4 |
| Month | 3.50 | 4 |
| Divisible | 3.70 | 4 |

At 0.6 only the annual rule preserves the line. With continuous time in this example the minimum is positive throughout and the buyer funds only above 0.8. The annual reversal depends on indivisibility. The [issuer evidence](contracts.md#the-calendar-can-change-within-a-contract) distinguishes the interval used to set a price from the ability to change it unilaterally.

**Financing can dominate the timing effect.** Suppose a solvent third party guarantees an irrevocable credit line of 4 available before each shortfall. It covers the same prefixes as the cash grant. If the entire arrangement costs the buyer 10% of face value, 0.4 is below 3.5. There is no draw when the incumbent responds by keeping prices normal. The 10% figure is an assumed fee. Include the expected cost of calls, collateral, repayment and failure of the lender in any application. If the entrant can already obtain such credit privately the need for a public intervention may disappear.

### Intent cannot be read from price

A commercial prize of 11 alone produces the same incentive to discount as 8 commercial plus 3 political. More generally, equal totals are observationally identical for a given buffer, calendar and grant. Whole periods make the threshold even less informative. A prize of 10.1 already buys the same five-year option as 11 here. Observing low prices, even followed by exit, cannot distinguish these motives. The model also omits ordinary learning, overcapacity, liquidation and end-use demand changes.

The test would compare a documented change in the political value of control against unchanged commercial returns, entry costs and inventory, plus a separate change in the entrant's credit. Look for contractual repricing authority, irrevocable financing, alternative bids, qualification dates and actual exits or re-entry. If a line with a verified buffer above the predicted requirement exits, check the other obligations and the assumed closure rule before assigning motive.

## Proofs

[QualificationWait](../../proofs/ResearchLab/Economics/QualificationWait.lean) proves `low_le`, `continuous`, `prefix_iff`, `affordable_iff`, `funded`, `first_iff`, `first_best`, `buyer_best`, `outcome`, `late`, `line`, `uncalled`, `last_covered`, `dearer`, `earlier` and `same_prize`. The `continuous` lemma here just counts a consecutive list of discounts. [ContinuousCover](../../proofs/ResearchLab/Economics/ContinuousCover.lean) gives `protected_iff` and `rounding` for real durations. [Survival](../../proofs/Studies/Survival.lean) verifies `stakes`, `budget`, `gap`, `intervals`, `prices`, `pass_through`, `divisible` and `credit`. [CapitalShift](../../proofs/Studies/CapitalShift.lean) joins these choices to the supplier's six extra physical slots.

[Enumeration](bargain.py) compared all price paths through five periods on 3,456 markets and multiple grants, 295,488 paths altogether. The six-year example follows from the general proof. Divide the money entries of [the timing record](bargain.json) by its stated denominator of ten. The [replay](README.md#replay) checks buyer and sender ties separately.
