# Can a breakthrough tomorrow kill a US–China deal today?

**Yes, even when both sides know the odds and can pay each other up front.** Suppose a joint project costs 18 and yields 20. Tomorrow an AI-assisted substitute might give China a much better alternative. If the original price is too low, Beijing will reopen it. If it is too high and the substitute fails, Washington will. When no single price survives both outcomes, lost production during renegotiation can cost more than the entire gain from signing.

**A stronger Chinese fallback need not mean more conflict.** At even odds the project below fails. If the substitute is certain to work, the parties price that in and sign. Even when the project fails, both can walk away peacefully. Whether either side tries to compel a concession, let alone uses armed force, depends on separate choices.

These are results of an exploratory game. The numbers illustrate incentives. They give no probability of war or revision to the [Taiwan assessment](taiwan.md).

## A price that both sides will honor

Imagine a US–China agreement to open access to a production service in exchange for guaranteed orders. Both sides must equip and qualify a line today. Tomorrow software may let the Chinese line meet a customer specification without the US service. The relevant observation is an **accepted alternative by the deadline**. Training a model or installing machines alone does not establish it.

Treat each government and its firms as one risk-neutral player. All payoffs are present values in transferable units, US first. Costs, probabilities and rules are common knowledge. No third country or further round.

1. **Today.** Washington can decline or propose a signed payment `t` to China and a rule for China's share `x` tomorrow, between 0 and the project's gross value `S`. A negative payment runs the other way. Beijing may reject. Either refusal gives the continuation `(U,C)`, initially `(0,0)`. Acceptance simultaneously settles `t`, commits each to spend 9 and closes today's other options. Without that investment neither gets the project or its salvage value.
2. **Tomorrow.** Both see the Chinese line's outside value `v`, low `L` or high `H`. Initially no outsider can certify which. The price can depend only on a pre-agreed verifiable report, initially a constant. Washington can reopen first. If it passes, Beijing can reopen. Otherwise the exchange clears automatically at `(S−x,x)`. No informal top-up, joint amendment or substitute reporting scheme can change the price before interruption.
3. **After either veto.** The first veto costs `d` in lost joint output and restarts negotiation. The opener also forfeits a posted bond to the other side, `u` for the US or `c` for China, initially zero. Assume the veto is verifiable and collection automatic. Washington now makes a final offer out of `S−d` or exits. Beijing may refuse. Exit yields `(A,v)`, before the bond transfer. The asset can be redeployed. There is no promise to forgo a profitable new offer.

Assume nonnegative gross values, costs and bonds and `A+H ≤ S−d`. Accept, offer and honor on ties. Washington therefore offers exactly `v` after reopening. Less induces exit, more gives away value. The bond has already changed hands. Payoffs excluding today's sunk terms are

| Path | US | China |
|---|---:|---:|
| Honor | S−x | x |
| US reopens | S−d−v−u | v+u |
| China reopens | S−d−v+c | v−c |

If Beijing would reopen, letting it do so gives Washington `u+c` more than opening first. Otherwise Washington compares the first two rows. Thus **the original price survives exactly when**

```text
v − c ≤ x ≤ v + d + u.
```

The two states have a common price exactly when **H−L ≤ d+u+c**. One choice is `max(0,H−c)`. This compares the spread of possible outside values under one report to what each party would give up to reopen. A known change in the level can move the price without widening that spread.

## The cost of signing

If the intervals overlap, keep both states. Otherwise any price sacrifices at least one. Price for the more probable state and lose output only in the other. With high-state probability `p`, the smallest reopening probability `r` is zero with overlap and `min(p,1−p)` otherwise. A lottery over prices independent of the state cannot improve on the best fixed price.

Let `B` be China's expected continuation payoff from the table. Beijing requires `t ≥ C+9−B`. Washington offers equality if worthwhile. Its advantage over declining is then the entire net joint gain

```text
G = S − 18 − U − C − d r.
```

Sign exactly when `G ≥ 0`. A larger transfer can give both strictly positive gains if `G > 0`. An unrestricted signing payment solves the division problem. It cannot buy back lost output or influence a later veto once paid.

Take `S=20, A=2, L=1, H=9, p=1/2`. With binding future performance, `x=10, t=0` gives each **+1**. With no bonds and `d=6`, the intervals are **[1,7]** and **[9,15]**. At `x=8` one side reopens in each state. The best fixed price still loses 3 in expectation. For instance, at 1 China's expected receipts are 5, so it needs 4 today. Washington expects 12, can spare only 3 after setup, and declines. The joint gain of 2 becomes a loss of 1.

### Can faster settlement hurt?

| Lost output per reopening d | One best x | Share reopened if signed | G | Today |
|---:|---:|---:|---:|---|
| 8 | 9 | 0 | 2 | Sign |
| 6 | 1 | ½ | −1 | Decline |
| 4 | 1 | ½ | 0 | Sign on tie |
| 2 | 1 | ½ | 1 | Sign |

**Faster renegotiation can first destroy the agreement, then restore it.** At 8 the interruption deters a US veto at 9 even in the low state. At 6 that protection disappears. Below 4 the occasional interruption is cheap enough to bear. Over the allowed range `0 ≤ d ≤ 9` refusal occurs exactly for `4 < d < 8`. A costless amendment before any interruption would erase this loss. It would invalidate the argument for deliberately slow review.

At `d=6`, if AI raises the probability of successful substitution from zero to one, refusal occurs exactly for **1/3 < p < 2/3**. At certainty, sign at 9. Using the average outside value of 5 at even odds would predict signing at 5 and miss the failure.

This result holds today's refusal payoffs fixed. Suppose the new technology also gives China an independent project worth 3 net without signing. Even with certain qualification, the joint gain relative to refusal falls from 2 to −1. That rejection needs no commitment problem.

## What to verify

Two distinct remedies restore the deal at even odds and `d=6`.

- **Verify the veto.** Two units of collectible bonds in total close the gap. With one each, set `x=8`. One unit total still leaves half the states exposed. Recording who objected without any enforceable consequence changes nothing. Funding costs above 2 would eat the entire gain.
- **Verify the substitute.** Allow a separate price for each certified report. For each report take the smaller of its two joint probabilities with the true states, then sum these smaller probabilities. With disjoint intervals this is the minimum reopening rate. It is the error of predicting the more likely state within each report. With equal priors and a symmetric 75% accurate test, quote 1 or 9. Expected lost output falls to 1.5. Signing survives a test fee up to **0.5**, even though one quarter of bargains still reopen. A perfect test preserves all 2 before fees.

A report must arrive before the veto decisions. If only one party knows the state, can manipulate the result or can selectively delay disclosure, these prices need a new incentive analysis. The calculation assumes a fixed test and charges its fee only on signing.

### Who gets to name the new price?

Keep the same machines and exit values, but let **Beijing** make the final offer. It gives Washington its exit value of 2 and keeps 12 in either state. Both honor an original price of 12. China pays 3 at signing and the project proceeds. Its own stronger alternative no longer changes the renegotiated price.

More generally, draw the final proposer **after** a veto. If Washington proposes with probability `q`, China's expected receipts before bonds are `q v + (1−q)(S−d−A)`. The spread therefore shrinks to `q(H−L)`. Even a **one-in-four chance for Beijing** closes the gap here. At `q=3/4` the two values are 3.75 and 9.75. Offer 9.75 and neither reopens. At `q=4/5` the project fails again. The exact threshold, like the two-unit bond, relies on honoring ties. Strict incentives require a little more protection.

## What follows refusal

Change the outside option. At `d=7` and even odds, the best project nets −1.5 before comparison with refusal. Suppose only Washington can initiate escalation on this issue, immediately after refusal. It chooses among waiting for `(0,0)`, economic pressure and an armed conflict lottery with given net expected payoffs `F`. Ties favor waiting, then pressure. Those choices expire on signature. The armed option is an extra assumption about a political dispute. There is no military technology in the production game.

Pressure costs Washington 1 up front. Beijing can concede a transfer of 3 or resist. After resistance Washington can drop the measure for no further payoff or enforce for an additional `(e,−4)`. Drop and resist on ties. At `e=1` enforcement is credible, so China concedes and pressure yields `(2,−3)`. At zero Washington would drop, China resists and Washington never starts.

| e | F | Best outside path and payoffs | G | Result |
|---:|---:|---|---:|---|
| 0 | (−1,−4) | Wait (0,0) | −1.5 | No project |
| 1 | (−1,−4) | Pressure (2,−3) | −0.5 | Coerced concession |
| 1 | (3,−4) | Force (3,−4) | −0.5 | Armed conflict |
| 1 | (3,−7) | Force (3,−7) | 2.5 | Sign |

In the last row China can pay 3 today to avoid a worse outcome. That result depends on transferability. The force row depends on a further restriction. Allow a smaller, immediately enforceable settlement after project refusal, with Washington proposing a transfer up to 4 before choosing its next action. China accepts 4 on a tie against force. Washington prefers 4 to 3. **The project still fails, but the parties settle.** A cap below 3 cannot do that here. At 3 assume Washington settles on a tie. Observing a rejected project alone identifies none of the escalation payoffs or opportunities to settle. A signed project also cannot exclude a separate conflict over Taiwan.

## Evidence and the next test

| Observable fact | Limit on its use |
|---|---|
| The 2020 US–China Phase One text provides for [consultation, possible suspension and withdrawal in a bad-faith dispute, Article 7.4(4)(b)](https://ustr.gov/sites/default/files/files/agreements/phase%20one%20agreement/Economic_And_Trade_Agreement_Between_The_United_States_And_China_Text.pdf#page=78). [Articles 8.2–8.3](https://ustr.gov/sites/default/files/files/agreements/phase%20one%20agreement/Economic_And_Trade_Agreement_Between_The_United_States_And_China_Text.pdf#page=82) allow written amendments and either side's termination, normally effective 60 days after notice. | Exit and adjustment are distinct rights. Notice days do not measure lost output. This document supplies no veto bond for our project. |
| [Maxeon's 2022 filing, PDF p. 104](https://www.annualreports.com/HostedData/AnnualReportArchive/m/NASDAQ_MAXN_2022.pdf#page=104) and [SEC copy](https://www.sec.gov/Archives/edgar/data/1796898/000179689823000025/maxn-20230101.htm) describe either party's right to cancel undelivered Maxeon 6 volumes in 2023 after a specified polysilicon cost move and failed repricing. | One [commercial illustration](../advantage/contracts.md), with negotiation before cancellation. If repricing avoids interruption, the main friction here disappears. |
| The [January 2026 US chip rule, PDF p. 3](https://www.govinfo.gov/content/pkg/FR-2026-01-15/pdf/2026-00789.pdf#page=3) describes third-party technical checks, including sampling. | Verifying chip capabilities differs from certifying customer acceptance or the value of a competing line. See the [license and shipment comparison](../material-pressure/license_demand.md). |

For a particular service, seek the original change clause, both executable fallback bids, an independent qualification run and a time-stamped offer to revise terms **before production stops**. Compare uninterrupted quantity with completed deliveries during review at the same deadline. Record which price revisions were authorized, who could trigger them, actual forfeitures and refusals as well as accepted projects. A credible costless adjustment, or an alternative already available without investment, would change the comparison. If a government can still escalate after receiving payment, its restraint also needs a separate incentive test. These records do not settle those questions.

## How this differs from earlier work

[Relief](pressure.md) and [capacity](../trade-stop/game.md) ask whether a sender would carry out pressure and a supplier would build. [Qualification](../advantage/timing.md) asks whether a replacement survives. The lab's [earlier power shift](../material-pressure/shifting.md) varies today's shipment and secured payment. [First upgrade](../capital-worlds/first-upgrade.md) studies who wants to move first and [settlement](../capital-worlds/settlement.md) uses future punishment. Here either side can demand revision in the **last** period. We solve how much production a single price must put at risk and when a noisy test saves enough to justify signing.

[Fearon (1995), PDF p. 4](https://gamef21.classes.ryansafner.com/readings/Fearon-1995.pdf#page=4) distinguishes private information from inability to commit. [Powell (2006), p. 183](https://slantchev.ucsd.edu/courses/ps143a/readings/Powell%20-%20War%20as%20a%20Commitment%20Problem.pdf#page=15) compares shifts in power to bargaining surplus. [Maggi and Staiger (2018), PDF pp. 1 and 6](https://bpb-us-e1.wpmucdn.com/sites.dartmouth.edu/dist/b/2093/files/2019/05/TradeDisputeSettlementIER2018.pdf#page=6) study renegotiation with imperfect verification. [Liu and Wen, v2](https://arxiv.org/pdf/2111.15598v2#page=1) model barriers and preventive trade war. Those are antecedents. None supplies our payoffs. [Eight local abstract searches](shifting-evidence.json) found just the Liu and Wen preprint. We checked the sources on the web. Coverage of economics journals is limited.

## Replay

From the lab checkout with its locked environment and pinned Lean on PATH, run the first command using Git alone.

```sh
python research/leverage/shifting_power.py
python -m pytest -q research/leverage/test_shifting_power.py
(cd proofs && lake build ResearchLab.Economics.ShiftingPower && lake env lean CheckShiftingPower.lean)
uv run --locked --offline --with fonttools==4.69.1 python research/leverage/shifting_evidence.py .local
```

[Python](shifting_power.py) reproduces the [record](shifting.json), comparing the formulas with all reoffers, both vetoes and every original price in 720 small games, 11,520 paths and 86,400 price comparisons across 10,800 weighted cases. [Tests](test_shifting_power.py) also enumerate first offers. No held-out predictions.

[ResearchLab.ShiftingPower](../../proofs/ResearchLab/Economics/ShiftingPower.lean) proves `optimal` (attainable minimum veto weight) and `affordable` (a weighted margin can cover the loss iff it covers that minimum times d). Integer ticks, nonnegative costs and weights, `0 ≤ L ≤ H ≤ S−d`, one report at a time. Scale rational weights separately. The [Lean check](../../proofs/CheckShiftingPower.lean) matches eight numerical rows. The bargaining protocol, credible reoffer argument, political choices and empirical interpretation remain outside those proofs.

The [offline reader](shifting_evidence.py) checks 18 passages and seven hashes. Put the three new PDFs in `.local/crisis-bargaining/v1/`. The [manifest](shifting-evidence.json) points to four earlier entries. Named copies in the same directory or objects under `--archive DIR` work for all seven. The default archive is the PN51 lab SHA-256 store. [Lineage](../../frontier/lineage/shifting.json).

[Release shifting-v1](../../releases/shifting-v1.json) pins this calculation. Run `just replay shifting-v1 shifting`, `just replay shifting-v1 shifting-data`, `just replay shifting-v1 cached-shifting proofs/.lake/packages` and `just replay shifting-v1 knowledge` with the pinned environment and inputs.
