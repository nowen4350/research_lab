# What would a supplier give up to provide the backup?

[Study guide](README.md) · [Earlier single-project case](../trade-stop/game.md) · [Survival before qualification](timing.md)

A supplier can earn more from a partial fix because continued scarcity pays a premium. A buyer wanting full protection has to compensate the supplier for passing up the partial fix. If automation makes that competing project cheaper faster, **the minimum payment for full protection can rise as its construction cost falls**.

## One plant and several possible uses

Assume one supplier controls a resource that can do exactly one job, including the option to stay idle. For each job `i`, solve the later game first. Let `rᵢ` be the supplier's private profit after costs and `vᵢ` the buyer's value, both before any new fee. The buyer can commit to any nonnegative schedule payable on verified completion, whether a dispute occurs or not. It values a fee of one at cost `p ≥ 0` in its own units. The supplier maximizes profit and accepts the requested job on a tie. There is a best available private use.

- The best unassisted return is `O = max rⱼ`. The cheapest implementing fee is `Fᵢ = O − rᵢ`. Any lower fee leaves an alternative with a strictly better return. Paying exactly this amount on the chosen job and zero elsewhere suffices.
- The buyer maximizes `vᵢ − p Fᵢ`, equivalently `vᵢ + p rᵢ`. The common deduction `p O` matters for the level. A higher outside return can reduce what the buyer captures even when the same project wins.
- If the supplier rejects the intended project on a tie, one more payment tick suffices. In continuous money the infimum need not be attained. Equal rankings leave multiple buyer choices. A zero-fee supplier choice is always available. An order to leave a profitable line idle could itself require compensation.

With the same best alternative, a fee changes by the gain on that alternative less the gain on the target. If the identity changes, replace the first gain with the change in the maximum profit. Internal payments cancel from the **ranking** at `p = 1` only if later behavior and all other payoffs stay fixed. An exclusive option, a price floor on delivered units and an enforceable claim to a physical line can have different effects. The [Lynas purchase example](../trade-stop/game.md#what-can-be-observed) motivates the distinction.

## Who pays the premium?

Reuse the [earlier continuation game](../trade-stop/game.md#same-eligibility-to-build-different-incentive-to-do-it). Take the weight of a potential dispute as `q` between zero and one. All options are observed before the sender acts. The buyer's gain is relative to a concession worth −1. Only pressure that continues earns the supplier a premium of 4. Either build costs 3 net of ordinary revenue. Use `p = 1` and assume a third party pays the premium.

| Project | Play in a dispute opportunity | Private return | Buyer gain | Ranking |
| --- | --- | ---: | ---: | ---: |
| Idle | Concede | 0 | 0 | 0 |
| Partial, called bridge | Resist, pressure continues | 4q − 3 | q | 5q − 3 |
| Full, called shield | Deter | −3 | 5q | 5q − 3 |

Both builds beat idle strictly above `3/5` and **tie one another for every q**. At `q > 3/4` the partial build earns positive profit on its own. Buying the full alternative now costs `4q`, versus 3 if this supplier could only build full or stay idle. At exactly `3/4` the formulas coincide. For different suppliers able to build simultaneously, the outside option and the later game's payoffs both need recomputing.

Now have the buyer pay one of the four units of the premium if pressure persists. In the partial case, resisting costs 4 instead of 3 plus the common sunk loss of 1. The policy benefit is 4. The buyer resists on the tie. The partial option now adds zero to its payoff, but the supplier still earns the whole premium. Full coverage beats both alternatives for `q > 3/5`. Charging the buyer **two** units instead makes it concede. Pressure stops and the premium disappears. The partial project's ranking is now −3. Holding the original quantity and revenue fixed through that response would be a mistake.

## When both projects get cheaper

Keep one unit charged to the buyer. Assume the same engineering change saves `2s` on the partial build and `s` on the full build, for `0 ≤ s ≤ 1.5`. The exposure to the change is a hypothesis. With no change in later service, the two rankings are `4q − 3 + 2s` and `5q − 3 + s`. Full protection wins strictly if and only if

**`3 < 5q + s` and `s < q`.**

The minimum fee for full coverage is `max(3 − s, 4q + s)`. It falls while inactivity is the best private option, then rises as the competing project improves. At `q = 1` the supplier prefers the partial project throughout.

| Saving s | Partial cost | Full cost | Minimum full fee | Buyer net if full | Best choice |
| ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 3 | 3 | 4 | 1 | Full |
| 1 | 1 | 2 | 5 | 0 | Tie |
| 1.25 | 0.50 | 1.75 | 5.25 | −0.25 | Partial |
| 1.50 | 0 | 1.50 | 5.50 | −0.50 | Partial |

With equal savings on both projects and an unchanged best alternative, the fee stays flat. If the full project benefits more, the fee falls. Requiring payment only for crisis deliveries can give the full project no additional revenue in equilibrium.

## What could overturn this explanation?

Look for a supplier with two documented mutually exclusive bids, their completion terms, private costs, fallback revenue and the identity of the party paying scarcity charges. A claimed rise in the minimum fee needs an increase in the outside option exceeding the target's gain. Independent capacity, borrowing limits, asymmetric information, bargaining over surplus, a power to force delivery or a premium surviving deterrence require a different comparison. The [contracts](contracts.md) demonstrate different pricing rules. They supply none of the illustrative payoffs.

## Proofs

[ExclusiveOffer](../../proofs/ResearchLab/Economics/ExclusiveOffer.lean) proves `nonneg`, `necessary`, `affordable`, `induces`, `bill`, `optimal`, `comparison`, `strict`, `internal`, `change`, `switches` and `premium` for integer-scaled payoffs. [BackupMenu](../../proofs/Studies/BackupMenu.lean) proves `baseline`, `payer`, `same_rank`, `indifference`, `concession`, `payoffs`, `fallback`, `threshold` and `switch` using `q=h/t` and `s=x/t` for positive denominator `t`. The [record](bargain.json) uses that denominator as the monetary scale too. Divide by 4 in the automation rows.

[Enumeration](bargain.py) checked 50,490 nonnegative schedules over 675 small menus, including fees to other options and zero transfer cost. Each fee ranges from zero to one tick beyond the private payoff spread. The proof establishes why larger fees are unnecessary. [Replay](README.md#replay) also checks that the three starting games match the earlier Lean definitions.
