# What survives a sudden US–China trade stop?

**The important unknown is how quickly a buyer can qualify another source and actually get the right part.** A small trade share can coexist with a severe production constraint. Accounting for stocks, eligibility, timing and the response of third countries changes the answer more than counting an extra layer of company names.

This study separates three questions. What crossed a border, what could replace it by a deadline, and what service reached the customer? We can measure the first, bound parts of the second and still be missing the third.

## When should a shared crew split up?

[Coupled repairs](coupled-reserve.md) compares two recovery policies, a noisy early diagnostic and exact feedback after work begins. Use `just verify-coupled-reserve` from Git, then [repeat the numerical and proof checks](coupled-reserve.md#replay).

## What can we guarantee between measurements?

[The variance peak between readings](filter-clock.md) extends the inventory comparison method to a scalar Kalman filter. Run `just verify-filter-clock` from Git, then [check the proofs and archived evidence](filter-clock.md#replay).

## How much capacity can a buyer count on?

[The two-vehicle study](trips.md) proves what remains for a second order when the carrier can choose any plan below a price ceiling. Run `just verify-trips` from Git, then [rebuild the comparisons](trips.md#reproduction).

## How far can a losing bid change a price?

[The losing bid that set every winner’s bill](sealed.md) compares a verified allocation and invoice rule with SAT-based optimization and linear programming. Run `just verify-sealed`, then [check the proof, benchmarks and source example](sealed.md#reproduction).

## When can prices implement the best purchase?

[Storage, allocation and competitive equilibrium](clearing.md) derives all possible terminal stocks and compares the purchase rule with integration. Run `just verify-clearing`, then [check the proof and solver](clearing.md#reproduction).

## Can a new pairing meet an inventory target?

[Full paper on the missing supplier rate](stock-fit.md). A nearly exact prediction can give the wrong decision near a threshold. Run `just verify-stock-fit` for the matrix and trajectory checks, then [the proof and source replays](stock-fit.md#reproducibility).

## If office labor becomes nearly free

[Follow compensation through the same suppliers](desk_prices.md) for the US and China. The comparison for electronics reverses when finance and insurance join the eligible industries. [Replay](desk_prices.md#replay).

## Which US factories lose output in 180 days?

[Vehicles lead the broad screen](stop180.md) in 2,752 of 3,888 cases. The historical transfer test falls short. [Check solar and battery quantities separately](solar_battery.md), where one day of qualification delay can lose a whole day of production. Run `just verify-stop180` before the [full replay](stop180.md#replay).

## What if China stops exporting worldwide?

[Protect civilian orders before committing to an emergency program](civil-reserve.md). Keeping current services running can still leave too little equipment to replace what wears out. The calculation separates measured magnet weights from the international industry accounts. Run `just verify-civil-reserve` for the examples and `just replay civil-reserve-v1 civil-reserve-data` for the original inputs.

[What if buyers order early after a short shipment?](order-agents.md) Compare the effect of one buyer reacting with all buyers following suit. Run `just verify-order-agents` for the small examples and `just replay order-agents-v1 order-agents-data` for the network and evidence.

[When can a proof replace a simulation?](policy-proof.md) See when early orders have no physical effect, when a fair coin achieves 95% of the best delivery guarantee and how a price tree reveals future information by mistake. Run `just verify-policy-proof` for the exact examples and `just verify-proofs` for the general results.

## If trade stopped tomorrow

Illustrations using the earlier patterns of trade as a requirement. No claim that a stop will happen, that any government will choose a particular action or that firms follow the model.

| Loss imposed | US cooling equipment imports remaining | Best US total with flexible reassignment | Best US total with illustrative acceptance limits |
| --- | ---: | ---: | ---: |
| Bilateral stop only | 86.44% | 99.00% | 88.91% |
| Also lose a quarter of the remaining foreign goods | 64.83% | 97.21% | 75.23% |

The first column counts [January–October 2026 equipment](cooling.md) against 8,456,127 imported items, with no replacement. The other two are alternative maxima for [all US final orders in the 2024 accounts](economy.md), weighted at that year's basic prices. They allow domestic reassignment with fixed recipes and protect surviving foreign commitments. In the last column a producer can take no more than 110% of its surviving receipts of an input if it originally cost at least 0.1% of that producer's output. Neither threshold was estimated.

In the [joint experiment](economy.md#can-everyone-get-the-same-extra-supply), withholding a quarter of Chinese goods to third countries also matters. All 50 areas compete for the same available supply. A separate [repeated-order experiment](economy.md#where-does-a-collapse-come-from) can generate a collapse if buyers never change order sizes. A small exact example proves that an order change can prevent that collapse with the very same import loss. Nothing here gives a GDP prediction.

## Follow a product through the chain

[How much of the extra production can change class?](redirect.md) An LP searches the schedule. Lean checks the timing thresholds. A reverse auction tests whether allowing partial awards changes the best commitment.

[Who sees the order and who signs?](selection.md) Observation can erase the advantage of mixing. For paid extras that can fail before stocking, [Studies.AwardSelection.cheaper](../../proofs/Studies/AwardSelection.lean) shows the order improves worst regret only below one failure in six signed additions. Run `just verify-award-selection` for the bid and cost checks.

[What fraction of posterior draws satisfy the order?](posterior.md) For two designs and one million units, [Studies.CoolingMix.canComplete_iff](../../proofs/Studies/CoolingMix.lean) decides feasibility given extra copper and steel in grams. Run `just verify-posterior` for the Lean counts and exact comparison.

[How fast, and how sensitive to dependence?](fast-posterior.md) Run `just posterior` for exact results. [Studies.CoolingMix.lot_boundary](../../proofs/Studies/CoolingMix.lean) checks the 11-lot threshold for one-tonne copper and seven-tonne steel lots with the earlier budgets and flexibility. `just verify-fast-posterior` compares the bounds with two linear programs.

[When does a report change the order?](commitment.md) Run `just verify-commitment` for exact decisions with two designs and one million units. [Studies.CoolingMix.copper_optimal and guarded_optimal](../../proofs/Studies/CoolingMix.lean) cover accurate counts and a possible extra reported lot. The [menu rule](../../proofs/ResearchLab/Information/ThresholdMenu.lean) applies to complete orders. [CheckCommitment](../../proofs/CheckCommitment.lean) checks weights and scores in `just verify-proofs`.

1. **[Replacement imports](cooling.md).** In May–July 2025 other suppliers covered 43.5% of the decline in Chinese equipment, against 97.0% for separately imported compressors. Both predictions failed. Under a separate expansion scenario the US receives more equipment than needed in ten months and still needs 161,250 items at the start. Keeping five classes separate raises that to 488,535.
2. **[Factories](factories.md).** Thai equipment receipts in the US rose while Thai factories reported falling worldwide export sales of window units in 2026. A timing model can fit these series. It can also fit wrong-year controls, so it cannot authenticate the source.
3. **[Origin and control](chains.md).** Five of seven selected rulings giving a non-China origin describe a Chinese compressor in every documented variant. Preserve origin, production location, parent, component and association as separate dated links. The [consumer recall test](recall.md) raises balanced accuracy from 0.718 to 0.751 but still calls 146 of 351 negatives positive. Do not promote a suspected link to an observed supplier.
4. **[Materials](materials.md).** Atoms, blend fractions and equipment bills limit which inputs can be counted together. One illustrative budget buys 998,700 units across two designs, falling to 888,911 if embedded wire also consumes the scarce copper.
5. **[Doubling](doubling.md).** Doubling US final machinery orders during a stop requires at least 1.808 times baseline machinery activity under fixed coefficients. Emergency plant ceilings assume fully supplied factories and suppliers. Even so, only 17 of 90 US manufacturing categories clear a doubling at the 2026 Q3 point estimates.
6. **[Households](households.md).** The preliminary 2024 US survey estimates 6.88 million households experienced loss of cooling after a breakdown they could not afford to fix. We still lack a matched panel linking missing imports to unfilled repairs and household days without cooling.

### Did the cooling result generalize?

A [follow-up comparison](../reallocation/) excluded the known products and scored 10,296 other tariff lines. Among highly exposed lines with a large decline from China, 74% measured in items and 69% in kg replaced less than half. The [sum of origins' old peaks](../reallocation/origins.md) failed its forecasting test. The [Census cross-check](../reallocation/#cross-check-against-cooling) also preserves the equipment and compressor conclusions despite different levels.

## How did the world adapt to the Iran disruption?

| Evidence | What it changes |
| --- | --- |
| [Oil and stocks](iran.md) | Against the prewar path, production elsewhere offset about 1.4 of 9.3 million barrels per day lost in the seven Gulf producers from March to November 2026. Lower use, forgone stockbuilding and actual draws closed the balance. The conclusion that lower use exceeded half the gap flips with an outside stock measure. |
| [European gas](gas.md) | In Q2 the EU imported less LNG from Qatar and less from other suppliers. It still delivered more gas domestically while putting less into storage. Recheck one unflagged Spanish zero before interpreting the later recovery. |
| [Fuel allocation](refiners.md) | Domestic use held up better than exports in five of seven economies in Q2 and four of seven in Q3. Pooling barrels reverses the second result. For three Korean fuel groups export volumes fell 21.3% while reported value rose 45.4% in March–June. |

The lesson for a US–China interruption is to measure **new production, shipments diverted from other buyers, stock changes and lower use separately**. Rerouting a barrel already counted in production does not create a second barrel. Neither the size nor speed of oil's adjustment transfers automatically to equipment.

**[Who finances the alternative?](game.md)** A supplier may profit when pressure persists and earn nothing extra when its own investment deters it. The choice can change if the buyer commits before the shock. The worked game and actual rare-earth offtake agreement have separate evidentiary roles.

## What was tested before scoring?

Historical tests, some informed by prior aggregates, pilots or related reports. These decisions reuse data and have different baselines. There is no combined accuracy estimate. The country-origin benchmark has its own prediction digest and is outside this tally.

| Protocol and first recorded revision | Pass | Fail | Open |
| --- | ---: | ---: | ---: |
| [US equipment and EU gas](windows-protocol.md) `e8d386e` | 0 | 4 | 0 |
| [Thai export counts](export-protocol.md) `866a2cc` | 0 | 0 | 2 |
| [Cooling affordability](service-protocol.md) `3c319d8` | 2 | 1 | 0 |
| [Factory reports](factory-protocol.md) `dc7f1f0` | 3 | 0 | 0 |
| [Detailed equipment](tariff-protocol.md) `cbec40e` | 1 | 2 | 0 |
| [Refinery deliveries](allocation-protocol.md) `e8b4e72` | 2 | 0 | 0 |
| **Total** | **8** | **7** | **2** |

The missing Thai quantities stay unresolved. [Recall protocol](recall_protocol.md) `e3efcbf`, [prediction digest](recall_lock.json) `7f0415b`. All larger scenarios, worked examples and exploratory checks need new tests before forecasting. A failed oil comparison remains in [the sensitivity analysis](iran.md#does-an-outside-count-agree).

[Search log](search.json) records two library snapshots, 86 queries and 14 selected readings. It has sparse coverage of government orders, current trade data and contracts. [Source records](files.json) list 251 files with dates or period-specific keys where available, hashes, URLs and request bodies for the Thai reports. The [oil record](iran-inputs.json) adds 23. [China's utilization rates](published-rates.json) are manually reviewed values with original and translated links. Source hashing alone cannot validate a reading or freeze an external website. No raw microdata or individual predictions are included.

### Which evidence is reused?

[The earlier leverage study](../leverage/) and this one share **seven files from identical requests**. Three US annual trade files and four EPA products add no independent replication. Two more hashes match across three pairs of requests with different periods, reporters and products. Both Vietnamese equipment export pages were empty, as were the matching magnet responses. The shared bytes contain **zero shared observations**. [The replay](replay_trade.py) checks the two request sets and the empty rows. The archived [earlier study](../../releases/leverage-v1.json) also reproduced its eight aggregates from 380 saved inputs after the graph flagged these links.

## Replay

From the repository root, with pinned dependencies already cached. Start with the Git-only checks.

```sh
just verify-trade-stop
just verify-trade-stop-examples
just verify-proofs
```

The first checks the six decision records, published aggregates and calculated examples. One file-dependent oil test skips without the archive. The second runs small examples in the separate [pinned numerical environment](market.py.lock). The third compiles the library and [checks selected JSON values](../../proofs/CheckTradeStop.lean) against the application proofs. Each linked note identifies its assumptions and numerical bridge.

For the full offline rebuild, restore the 274 named inputs (404,399,678 bytes) into `.local/trade-stop/v1/` using their individual digests. The directory argument below is the parent of `trade-stop`. Mutable sources may have changed. Keep the original names and versions. No command downloads new data.

```sh
IRAN_INPUT=.local/trade-stop/v1 just verify-trade-stop
just verify-trade-stop-data .local
just verify-trade-stop-market .local
```

[The data check](replay_trade.py) verifies every digest and 107 selected passages, then rebuilds the empirical outputs including recall predictions. [The separate market check](market.py) reads the large FIGARO matrix once and reproduces all three years, 27 local optimization brackets, 20 expansion cases, 19 joint solves and 54 paths. Budget about half an hour on the lab CPU for this last check. For a faster numerical run omitting the joint solves use `PYTHONPATH=. uv run --locked --offline --script research/trade-stop/market.py --data .local/trade-stop/v1 --local`.

## Which observation would change the conclusion most?

Obtain dated civilian orders covering both accepted and rejected replacements. Lock the product match, initial stock, supplier eligibility, due date and carryover rule. Compare predicted on-time completions using direct imports, documented components and actually accepted alternatives. Track how many units a new producer supplied above baseline and what it bought from the interrupted country. Use service records for the final step. If deliverable substitutes add no predictive value over direct imports, simplify the model.
