# Can deterrence work when nobody backs down?

**Yes. A credible rule can keep every challenger who would back down from ever starting.** Under that rule, every observed trade confrontation persists. In one version of this game the respondent is just as well off with discretion, even though it then sometimes wins a reversal. Counting wins misses the absent disputes.

[The handling robot example](ai_trade.md#when-retaliation-pays) left the probability of restoring trade open. Here the governments choose whether to start and respond. The result depends on whether the **initiator** has an acceptable backup. Its own improved fallback can erase the other side’s deterrent even with that other side’s economic exposure unchanged.

## Who enters

One issue, two countries and one opportunity. Each government values the incremental gains of its residents and any private value of the policy. Think of a trade restriction that can be withdrawn immediately. There are no other concessions or third parties. All dollar amounts are present values for the same horizon.

1. The initiator privately learns its net benefit D from continuing an unopposed restriction. It knows the response game and pays sunk cost C to start. Staying out gives both zero. D already nets out its own lost export rents.
2. After seeing a restriction, the respondent either absorbs a buyer loss L or replies at cost K. Without a reply the initiator keeps D. A reply costs the initiator B in lost access to imports if it persists. It can instead reopen, getting zero before C. If it reopens both measures lapse and the respondent loses K. Otherwise the respondent loses L plus seller rents R and K.
3. With prior q the initiator is flexible, with 0 < C < D < B. Otherwise its D exceeds B + C. That type always starts and persists. Initially 0 < q < 1, R > 0, K ≥ 0. Neither the prior nor the values are observed in customs returns.

Let x be the flexible type’s probability of starting and y the probability of **no reply** after a start. The respondent sees a flexible initiator with probability p = qx / (1 − q + qx). This is the chance a reply would restore exchange. A reply gains pL − (1 − p)R − K relative to inaction. The flexible type gains yD − C from entry.

## Solution

If q(L − K) < (1 − q)(R + K), even the full pool cannot justify a response. Both start, nobody replies. Otherwise set

    c = C/D
    t = (1 − q)(R + K) / [q(L − K)].

Now L > K. A flexible entrant prefers starting when y > c. The respondent prefers inaction when x < t. Multiplying the two payoff differences by positive factors yields y − c and t − x. These are exactly the two best responses in [ResearchLab.InsuranceSignal.Equilibrium](../../proofs/ResearchLab/Economics/InsuranceSignal.lean), reused from [the meeting game](../leverage/forum.md#what-an-agreement-reveals). With c and t strictly between zero and one, **ResearchLab.InsuranceSignal.mix** proves that x = t and y = c uniquely. At t = 1 both start and every y from c to 1 works. The proof covers normalized responses. The mapping to this trade game and the evidence assumptions are separate.

In the interior the fraction of opportunities producing disputes is (1 − q)(L + R)/(L − K). Among starters **p = (R + K)/(L + R)**. Greater exposure L makes a response more valuable, deters more flexible types, and makes the remaining disputes look harder. A low reversal rate alone cannot measure weakness.

## Remove discretion

Commit visibly and costlessly to answering every restriction before the other side moves. The flexible type stays out because it would lose C. Only the persistent type enters. No reply ever restores trade. If the commitment is unenforceable, the respondent facing only persistent initiators would prefer to drop it.

In the interior the expected loss under discretion is the start rate times L, since the respondent is indifferent after entry. Under commitment it is (1 − q)(L + R + K). Subtracting gives (1 − q)K(R + K)/(L − K). At K = 0 the two rules cost the same. A positive commitment expense above that difference eliminates the advantage of the automatic rule. This compares two rules, without claiming that either is the best possible commitment. If the responder cannot react in time, even a flexible type starts.

## A backup for China

Use the [civilian handling robot cohort](ai_trade.md#what-crossed-the-border), [paid execution](ai_trade.md#who-keeps-the-gain) and [price matching rule](ai_trade.md#a-backup-changes-the-offer). Assume free creation, $165 per released hour, 90 and 30 days to qualify the US and Chinese upgrades respectively, and 25% seller capture. The 2025 US and Chinese imports count 8,921 and six units from the other side. Opposite exports give 9,057 and 78. Neither series identifies eligible machines.

For this exploratory stress test China moves first. Set q = ½, C = $250, the two D values to $500 and $300,000, and K = 0. These are invented **net** gains, chosen after examining the ranges to make classification matter. Holding D fixed across reporters implicitly adjusts the gross benefit. All four rows cover 180 days. Starts are shares of hypothetical opportunities. Replies and reversible cases are shares **among starts**.

| Count source | Alternative arrives | China loses B if both persist | Starts | US replies | Reversible |
|---|---|---:|---:|---:|---:|
| Importers | None | $1,003.77 | 50.07% | 50% | 0.146% |
| Importers | 30 days late | $231.88 | 100% | 0% | 0% |
| Exporters | None | $13,049.02 | 50.94% | 50% | 1.836% |
| Exporters | 30 days late | $3,014.47 | 50.94% | 50% | 1.836% |

In the first pair US buyer loss stays at $229,065 and US seller rent at $335. **Only China’s loss changes.** Once B drops below $500 both initiators prefer to persist, so the US will never pay to reply. This reversal works for any lower D between $250 and $1,003.77 using the rounded figures with the strict inequalities checked on the originals. The exporter counts preserve deterrence. At 1,095 days the late alternative and price matching eliminate both buyer losses under either series. All results are incremental to the upgrade. If existing trade adds over $268.12 of loss for the initiator in the second row, the $500 comparison can flip again.

Reverse the direction at 180 days without a backup. Under either reporter the US as initiator has a flexible type but China as respondent requires more than 85% reversibility. At q = ½ both US types start and China never replies. This is a consequence of selected tasks, costs and rents. It does not rank national resolve.

## What would change our assessment

The [matched port fee suspensions](../leverage/truces.md#port-fees) establish that reversal is feasible. Multiple issues were negotiated together. They cannot identify this single-issue game. [Disagreement over a future price](../leverage/shifting.md#what-follows-refusal) can also end peacefully. There is no conversion from a lost sale or a persistent tariff to a probability of military action.

Before the next announced policy review, register all eligible measures including those never imposed. Separate discretion from binding response requirements. Record each side’s qualified alternative and normal business alongside incremental AI gains. Look for fewer starts and a lower share of reversible disputes after a credible change in response incentives. A fall in reversals with unchanged entry weakens the selection account, assuming stable opportunities, type mix and reporting. If we only see disputes, we cannot perform this test.

## Replay

Run `just verify-reply` for [the calculation](reply.py) and [best response tests](test_reply.py) including 270 small games. Run `just verify-ai-trade-data .local` for the [13 previously archived files](../../releases/ai-trade-v1.json), and `just verify-proofs` for the linked theorem. The solver uses rational best responses with the upstream floating point accounts. It rejects the tie D = B in the fixed-stakes comparison. [Dependencies](../../frontier/lineage/reply.json).

Exploratory on 27 December 2026. Budget one follow-up using existing inputs. The local abstract search used both collections, newest first, four hits per query, no date or availability filter. PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. The queries `"trade war" retaliation` and `"economic sanctions" selection` returned arXiv 2602.18938 and PMIDs 35729893 and 35083699, screened by title only. Zero hits for `"trade retaliation" bargaining` and `"deterrence" "selection effects"`. [Fearon’s abstract on selection in crises](https://journals.sagepub.com/doi/10.1177/0022002794038002004) motivates checking entry. No external estimate sets a payoff.

[Release reply-v1](../../releases/reply-v1.json) pins this calculation. Run `just replay reply-v1 reply`, `just replay reply-v1 ai-trade-data`, `just replay reply-v1 cached-forum proofs/.lake/packages` and `just replay reply-v1 knowledge` with the pinned environment and inputs.
