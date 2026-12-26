# How much production must be flexible, and when?

**In this stress test the first month matters more than the last contract.** With no delay, the first 85,037 slots of monthly flexibility suffice to reach the lowest possible opening stock of 161,250 units. One month of delay raises that minimum to 246,287 even with unlimited flexibility. These are scenario limits for import replacement. They do not measure what factories can actually switch.

[Calendar](tariff.json) · [LP and integer checks](redirect.py) · [Results](redirect.json) · [Lean application](../../proofs/Studies/Redirect.lean) · [Procurement game](reserve_game.json)

## One shared capacity

Reuse the [five US cooling equipment classes](factories.md) and the [interruption scenario](cooling.md#when-the-extra-units-arrive). January–October 2026 worldwide receipts set the monthly targets. Remove Chinese receipts immediately. Remaining base deliveries stay in their original classes. Starting in March, each class has hypothetical extra slots equal to a quarter of its non-Chinese receipts, rounded down separately each month. Compare 488,535 opening items with five separate inventories and the 161,250 lower endpoint of full pooling.

Here only **new production slots** can move. One released slot can serve any one class after a common delay of zero, one or two months. The conversion is one for one. The shared limit K is monthly across all five lines. Switching time, physical equivalence, qualification, yields and the assumed ramp are unmeasured. Opening inventory can be chosen in the correct specifications before January. Carry stock forward without loss. A missed deadline cannot be made up later.

For each class and month choose nonnegative whole quantities of inventory, released slots and new assignments. Minimize the sum of January opening inventories.

```text
Chinese loss + closing stock + releases
    ≤ opening stock + extra slots + assignments arriving this month
releases ≤ this class's extra slots
total assignments from a month ≤ total releases that month ≤ K
```

Closing stock becomes the next opening stock. The model allows waste, assigns nothing beyond October and requires no final stock. It has 150 variable positions including unused dates and 106, 99 or 92 inequalities respectively. This is a relaxation of factory operations. Sharing a trade code does not establish eligibility.

| Delay | Stock at K = 0 | At 25,000 | At 50,000 | Lowest stock at any K | First K attaining it |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 488,535 | 321,089 | 240,063 | 161,250 | 85,037 |
| One month | 488,535 | 331,913 | 252,725 | 246,287 | 56,438 |
| Two months | 488,535 | 348,447 | 302,725 | 302,725 | 46,913 |

The smaller thresholds with delay reflect **worse** attainable service from new production. January and February already consume 161,250. In March the remaining deficits on 3080, 6000 and 9000 are 1,818, 76,473 and 6,746. Their sum is 85,037. Same-month switching can cover those deficits. A month's delay means March must come from stock, irrespective of later capacity. The LP also has to cover the later months. Every column of the table uses an actual feasible plan and an equal lower bound.

## What Lean verifies

HiGHS searches the continuous relaxation. The script rounds candidate plans and row weights and accepts only nonnegative integer plans and zero or one weights satisfying every constraint and exact objective equality. It refuses an open gap. This certificate form is deliberately incomplete. A different LP may need rational multipliers, a different basis or integer search.

The [shared verifier](../../proofs/ResearchLab/Economics/LinearCertificate.lean) represents coefficients by repeated variable indices. For any selected set of inequalities, the checks work as follows.

1. `primal` checks a proposed assignment. `add_rows` sums the selected rows.
2. `same_value` preserves a sum under permutation. `dual` uses that result to cancel matching terms with multiplicity. Extra nonnegative terms can be discarded. `lower` turns this check into a numeric lower bound.
3. `relax` preserves feasibility as K increases. `threshold` combines a plan at K, a lower bound independent of K, and a stricter bound at K minus one. This proves the floor for every K and the exact first K that reaches it.

[Studies.Redirect](../../proofs/Studies/Redirect.lean) builds the rows from counts again. The solver emits data only. `lag0`, `lag1` and `lag2` each prove both conclusions for **all whole-number limits and budgets**. [CheckRedirect](../../proofs/CheckRedirect.lean) compares all 50 world/China pairs to the published input and checks the three results. The intermediate samples, auction, game and timing are outside these three theorems. The earlier [data replay](README.md#replay) separately checks what went into the table.

## Flexibility at auction

An illustrative reverse auction offers four blocks of 25,000 slots of monthly capacity. Pay the accepted ask. The price of one slot for the entire period is 0.5, 1.5, 2.5 or 4 times the cost of one opening stock unit. These bids are invented. Clearing takes cheaper offers first. At the last accepted price p, the unavoidable payment is at least p times quantity minus the sum of each cheaper block's full discount to p. The [code](reserve_game.py) checks equality. It makes no assumption that suppliers bid truthfully.

Choose a commitment before learning the delay. Observe the delay in time to choose opening inventory. Cost is payment plus required stock. With whole blocks the cheapest choices for delays 0, 1 and 2 cost 283,787, 302,725 and 352,725. Use these as fixed benchmarks for regret. A simultaneous zero-sum game puts the buyer's distribution over contracts against an adverse distribution over delays. This is a model of uncertainty. No government or seller is assumed to control the delay.

| Buyer rule | Worst expected regret in stock-equivalent units |
| --- | ---: |
| Best fixed whole-block purchase, 50,000 | 6,276 |
| Randomize between 50,000 and 75,000 | 5,703.30 |
| Allow a partial third award and choose 52,092 | 5,230 |

The LP buys 75,000 with probability 1,569/17,194, about 9.13%, and 50,000 otherwise. The opposing mix puts the same small probability on a two-month delay and the remainder on no delay. The [checks](test_redirect.py) evaluate both sides against every pure choice in exact fractions. These probabilities are strategic weights. If the delay can respond to the realized purchase, the guarantee changes.

The partial award was added after inspecting the whole-block solution. At 52,092 the three regrets are 5,230, 3,138 and 5,230. For **any** purchase K between zero and 100,000, the third ask gives a payment lower bound of 2.5K − 75,000. The [certified LP lines](redirect.json) give stock lower bounds of 390,063 − 3K and 302,725 at zero and two months. Against the fixed benchmarks the regret bounds are 31,276 − 0.5K and 2.5K − 125,000. They meet at 52,092. Mixing the two bounds with weights 5/6 and 1/6 gives 5,230 for any distribution over K. Thus no randomization improves on the partial purchase under those rules. Repricing the auction or changing the benchmark is a new problem.

## Replay

Run `just verify-redirect` with the [script lock](redirect.py.lock) and cached Python packages. Run `just verify-proofs` with [Lean](../../proofs/). The exact stored witness is checked, so an equally good new optimizer basis can trigger review. For a deliberate update, run `uv run --locked --offline --script research/trade-stop/redirect.py --write`, review the data changes, then refresh proof links and check the graph. The earlier [274-file replay](../../releases/trade-stop-v1.json) includes the tariff comparison.

On the PN51, three runs of the locked solver script including 81 inventory LPs, two games, checks and process startup took 1.25–1.49 s. Three runs of `lake env lean Studies/Redirect.lean` from the proofs directory with compiled dependencies took 6.45–7.09 s. The tasks differ. We did not benchmark doing LP search in Lean.

Exploratory scenario. The next test requires observed allocations of qualified extra production and release-to-delivery dates. Local abstract searches on PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, no year filter and five-result limit, found three hits for `"linear programming" "Lean 4"`, zero for `"minimum cut" "inventory"` and one for `"capacity flexibility" "inventory"`. None supplies the assumed switch rates.
