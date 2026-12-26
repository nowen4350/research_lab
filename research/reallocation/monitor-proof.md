# From two documented edges to a cutoff theorem

**A new study can reuse the cutoff result by supplying three bounds.** How many orders can other designs cover? How many units can bypass each of the two production steps by the deadline? If those three allowances together fall short of the order, losing the Chinese cell prevents full delivery under the stated model. We do not yet have those allowances for an actual buyer.

Run `just verify-monitor-path` with the [Lean environment](../../proofs/). It prints the data, compiles the application, checks the selected fields against both public records and prints the theorem signatures. The [study](../../proofs/Studies/Monitor.lean) can then be used through its shared [path theorem](../../proofs/ResearchLab/Economics/DependencyPath.lean) without loading a global network into the proof.

## What crosses the boundary

[The assembly study](monitor.md#a-documented-path) records what an applicant told Customs in ruling N349107. The [compiler](compile_monitor.py) selects the short path below from [the record](monitor.json), where each arrow points to a required input. It also selects six integer fields for a **separate** test of aggregate trade. It emits only literal data into a marked block of [Studies.Monitor](../../proofs/Studies/Monitor.lean). All assumptions and proofs stay outside the block.

```text
VN:monitor → VN:display_module → CN:open_cell
```

The compiler follows only design inputs. It ignores origin marking, ownership and candidate commodity classes. Failing to find a path leaves the question unresolved. A breadth-first search chooses one short witness, with no claim that this path has the tightest inventory limit.

Two checks serve different purposes. Lean proves `cell_route` by checking that the emitted edges connect the named endpoints in order. [CheckMonitor](../../proofs/CheckMonitor.lean) separately reads the two public JSON records, checks each edge against the stated design, confirms the absence of linked shipments and recomputes the US increase from the earlier annual totals. This guards against a bad projection or a stale build. The file reader, manual transcription and authenticity of the sources remain outside the mathematical proof.

## The delivery theorem

Use whole units for one order by one deadline. Take any larger network retaining the two required edges. The network can be incomplete and need not be acyclic. For every accepted edge from product p to input i, assume

```text
units(p) ≤ units(i) + buffer(p,i).
```

Here units(p) counts output allocated to this order, including released stock. Units(i) counts qualifying input made available for this step in the same accounting period. The buffer caps output that can bypass that input, for example from existing assemblies or approved substitutes. Keep all quantities nonnegative. A component cannot serve multiple orders just because it appears on multiple paths. This inequality is necessary for the modeled one-for-one step. It does not enforce joint resource balance, timing or feasibility of the whole network.

1. The [shared lemmas](../../proofs/ResearchLab/Economics/DependencyPath.lean) prove `path_bound` by induction and combine it in `input_floor` with [Exposure.interval](../../proofs/ResearchLab/Economics/Exposure.lean). The latter splits an order between the stated design and alternatives of bounded capacity.
2. [Studies.Monitor.cells_needed](../../proofs/Studies/Monitor.lean) gives the result below. It assumes a served order, retained edges and valid local bounds. It applies to any order size, with no estimate of this design's share of US trade.

```text
fresh Chinese cells ≥ max(0, order − alternative designs − monitor buffer − module buffer)
```

3. `cutoff` proves that zero fresh cells precludes service if the right side is positive. `cutoff_iff` goes further **only in the relaxed model**. With design capacity equal to the order and permission to place a total buffer budget anywhere, service with zero fresh cells is possible exactly when alternatives plus that budget cover the order. For sufficiency put all remaining demand into finished stock. This witness prevents an empty set of possible worlds from being mistaken for evidence of dependence.

For example, take an illustrative order of 1,000 with at most 700 covered by other designs and buffers of 80 and 120. Full service requires at least 100 fresh cells. A capacity to supply those 100 cells alone cannot guarantee delivery. For an actual forecast, test the assumed design against dated production records and replace the buffer and alternative limits with independently verified upper bounds. A newly qualified route can invalidate a bound even though the general theorem survives.

## What the trade totals cannot identify

The [earlier comparison](monitor.md#what-the-counts-permit) found 6,986,901 additional US monitor imports of Vietnamese origin. The [US series](diversion.json) is a net change. It gives no list of individual shipments. The two candidate Chinese LCD classes are independent scenarios. Neither class is assigned to the design.

Treat one hypothetical compatible module as necessary for each unit attributed to a given class, with at least 500 g per usable module. The numerical ceiling is the smaller of the reported count and the total net grams divided by 500, rounded down. Let all of that ceiling be available and ignore other uses.

| Theorem in Studies.Monitor | Exact consequence of the relaxed allocation |
| --- | --- |
| `driver_range` | If other sources could cover the whole gain, every integer attribution from 0 through 6,986,901 to modules with drivers fits. |
| `outside_threshold` | Modules without drivers cover at most 1,125,572. The comparison is feasible exactly when the outside pool can cover at least 5,861,329 more. |

The outside pool can include other Chinese products. The 500 g minimum is a sensitivity assumption. A verified lighter compatible unit, unreliable mass records or a different product mix would require a new application. No probability of dependence or misreporting follows from feasibility. Both trade results use the two-pool theorem directly and require no monitor design edge.

## Replay and reuse

- Run `just verify-monitor-projection` for [12 tests](test_compile_monitor.py), including removing a required edge, changing an unrelated branch and enumerating 512 small order, stock and alternative combinations. The [earlier source replay](monitor.md#replay) checks the underlying text and reported quantities. The [US data replay](diversion.md#replay) recovers the import comparison.
- For a deliberate input change, inspect the evidence, run `python3 research/reallocation/compile_monitor.py --write` and review the diff. Run `just verify-monitor-path`, `just proof-links`, `just verify-proofs` and the [graph checks](../../frontier/knowledge.md). The compiler does not revise proof statements or conclusions. A stale projection fails the default check.
- Reuse `ResearchLab.DependencyPath.input_floor` with a new path and application. Trace this one with `just knowledge why claim:monitor-cutoff`. A claim based on a different product must establish its own local inequality, evidence and units. Use `just knowledge impact assumption:monitor-unit --kind claim` to revisit the mass scenario separately.
- In disposable copies, removing the cell edge and adding one kg to the reported mass each failed the independent input check. Disconnecting the emitted path failed Lean's proof of `cell_route`. These tests check consistency, not honesty of the underlying records.

This is a proof and engineering pilot with no new survey. Local abstract searches on PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, no year filter, five-result limit, found zero hits each for `"supply chain" "Lean 4"` and `"supply chain" "theorem proving"`. The four hits for `"proof certificates" "graphs"` supplied no empirical premises.
