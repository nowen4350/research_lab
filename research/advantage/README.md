# Who gains power when software gets cheaper?

**A small reserve can matter more for bargaining than a large change in market share.** In one solved example a buyer needs three more qualified units to refuse a demand, four to deter it and 41 to reverse the leading producer’s share gain. The leading producer [still gains share](power.md#when-both-can-happen) when its rival delivers 67–99 units, enough to cover the entire 67-unit order. The larger producer can still earn less. Each threshold depends on a different observation. All three numbers are illustrative.

This is the first study of [the lab's top question](../../frontier/questions.md#worlds-power). A common software improvement can increase the value of existing equipment. It can also cheapen entry or improve a supplier's other opportunities. The direction for China and the United States remains open.

## Three decisions

1. **Which producer gains share?** [Equipment and orders](power.md) shows exactly when equal software gains tilt production toward the firm with more usable equipment per team. A bigger installed base alone does not decide it. See the [three cutoffs](power.md#an-order-for-67).
2. **What must a buyer pay?** If one supplier can choose between a partial and a full backup, the best competing use sets the price. [Both projects can become cheaper](offers.md#when-both-projects-get-cheaper) while the minimum payment for full coverage rises from 4 to 5.25 in the example.
3. **Will the replacement survive qualification?** [Discounts and cash](timing.md) solves a pricing game. Increasing the weight on a dispute can first protect the replacement, then leave it exposed, then protect it again. This reversal is sensitive to contract timing. In the example, a credible line of credit changes the decision before any money is drawn.

## What the evidence supports

| Check | Result | Limit |
| --- | --- | --- |
| [Finland's gas dispute](finland.md) · [locked test](summer-plan.md) | The buyer refused and deliveries stopped. A smaller contingency plan covers every 2022 summer day, while the larger calendar fails throughout July without storage. | Consumption had already dropped. Actual rates changed. This is a refusal with follow-through. It cannot establish deterrence. |
| [Automatic permitting](permits.md) · [locked test](protocol.md) | One of three predictions passed. Installers large elsewhere gained 9.78 points against peers on the equal-city calculation. Weighting by pre-period DC watts leaves 0.05 points. | The city driving the gain already averaged under one day for permit review. No individual usage link. |
| [US and Chinese factories](factories.md) | Estimated US panel production rose from 23 to 42 GW. Outside mainland China, estimated panel output rose while wafer output fell. | Reported output, capacity and compatible deliveries are different quantities. |
| [Imports and origins](origin.md) | US arrivals attributed to Indonesia exceeded a survey's entire Indonesian output by 4.73 GW. Switching to imports for consumption leaves 4.70 GW. | Stock, timing, product coverage, attribution and estimates remain unresolved. No misconduct inference. |
| [Supplier, contract and owner](contracts.md) | One issuer disclosed wafer deliveries, multiple pricing rules, changes of control and terminated contracts. | A monthly price index and a quarterly volume letter do not identify who can set prices or why. |

The empirical checks are separate. No California coefficient enters the production comparison or the games. No trade share calibrates a willingness to coerce. The [sources](files.json) and [local search](search.json) distinguish the retrieved material from assumptions. [Prior work](contracts.md#what-other-research-establishes) includes an existing theory of building power through cheap exports.

## What would settle more

The best next observation is the **date an independent alternative passes customer acceptance, with its financing and competing contracts visible**. Take one specified part and customer with an installed line and an entrant. Freeze the same engineering change, other inputs, required deliveries and prices at a fixed horizon before scoring. Obtain the customer's previous and replacement contracts, appraisal of the entrant's credit and evidence of its next best order. Compare the [three outcomes](power.md#how-to-test-it) and repeat for comparable Chinese and US operations. A usable backup can exist long before it wins much ordinary business.

A political test additionally needs a documented demand, the receiver's options, the sequence of refusals or concessions and implementation. Deterrence requires an independent way to measure the missing demand. Silence is compatible with no interest in applying pressure. No probability of conflict is estimated. Review any country-specific payoff, substitutability or political attribution assumption with the owner before using it to forecast.

## Replay

Run from the repository root on the lab host with the locked environment. The checks run offline. The [named release](../../releases/advantage-v1.json) preserves [the tested commit](https://github.com/nowen4350/research_lab/commit/576a68f1c1a28710960804a2c148851688fc048b) and all 34 input digests. For the four pinned checks see [the release guide](../../releases/#factories-and-suppliers).

| Command | Scope |
| --- | --- |
| `just verify-advantage` | Git only. Recompute the illustrative games, the locked contrasts from published totals where possible, the production scenarios and the tests. License-level forecast errors require the private replay. |
| `just verify-advantage-data .local` | Rebuild from all 34 saved [inputs](files.json) under `.local/advantage/v1/`, including the three California vintages and five Census archives. Checks 126 passages and the workbook definitions. The second pass uses [DuckDB](approval.sql) and [fixed byte positions](audit_inputs.py). |
| `just verify-proofs` | Build the [Lean project](../../proofs/), audit declarations and [match numerical inputs](../../proofs/CheckAdvantage.lean). Lean checks implications, arithmetic and the indicated JSON values. The separate readers check source extraction. |
| `just knowledge why q:worlds.power --kind assumption` | Trace the assumptions in [the dependency graph](../../frontier/knowledge.md). Use `just knowledge impact assumption:adv-time` for the effect of revisiting contract timing. |

For the [Finnish case](finland.md#proofs-and-replay), run `just verify-summer` from Git or `just verify-summer-lean .local` with [21 further inputs](summer-files.json) and the Lean package cache. These later records are separate from the original 34.

The [game record](bargain.json), [approval aggregates](pilot.json) and [production and flow record](stages-result.json) are public. Reproduction uses a private temporary directory for one application CSV at a time. No application, license list, individual forecast or full report is in Git. The [replay](replay_advantage.py) verifies locally archived files by name and digest. Mutable downloads may no longer match. Preserve earlier vintages.
