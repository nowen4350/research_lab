# Shared Lean proofs

Use this Lake project for results that several studies could apply. It pins [Lean](lean-toolchain) and [Mathlib](https://github.com/leanprover-community/mathlib4/tree/0df444a360eaa60ab8c11dca51a86af692955474) at 4.33.1. The [manifest](lake-manifest.json) records exact Git revisions. Earlier proofs about [warning times](../research/early-warning/Warning.lean), [queues](../research/productive-capacity/Worlds.lean) and [pooling](../research/procurement-locality/Pooling.lean) use only Std and keep their own replay commands.

## Run the checks

With [Elan](https://lean-lang.org/install/) installed, run from the repository root. Initial setup needs network access. Fetch the [compiled cache](https://github.com/leanprover-community/mathlib4/blob/v4.33.1/Cache/README.md) for the imports and their dependencies.

```sh
(cd proofs && lake exe cache get Mathlib.Algebra.Order.BigOperators.Group.Finset Mathlib.Data.Finset.Max Mathlib.Data.Real.Basic)
just verify-proofs
```

For a warm checkout run only `just verify-proofs`. It builds [ResearchLab](ResearchLab.lean) and runs the [axiom checks](Audit.lean). The separate Python QA suite does not install Lean. Keep .lake local. Change the toolchain, dependency revision and manifest together on a deliberate upgrade.

## Reuse a result

The [information module](ResearchLab/Information.lean) extends the [two-scenario calculation](../research/productive-capacity/worlds.md) to finite sets, real-valued losses and arbitrary observable signals.

| Result | Hypothesis to check in a study | Conclusion |
|---|---|---|
| `ResearchLab.oracle_bound` | Nonnegative weights and an oracle at least as good in every state | The oracle's weighted loss is a lower bound. |
| `ResearchLab.free_information` | A nonempty finite action set and a finite menu containing every constant rule | Some rule using the signal does at least as well as every fixed action before fees. |
| `ResearchLab.fee_threshold` | Before and after losses and the fee share units | The new option strictly improves loss exactly when the fee is smaller than the reduction. |

For expected loss use nonnegative weights summing to one. A noisy observation can be represented by states that include both the underlying condition and the observed signal. The rule sees only the signal. In a radiology workflow a mandatory review may delay every decision, including one that ignores the suggestion. Price that delay separately or change the feasible menu. The theorem does not promise a gain for a particular human or algorithm.

Inside this project use `import ResearchLab.Information`. Search by type with [Loogle](https://loogle.lean-lang.org/) and inspect hypotheses with `#check` and `#print`. We reuse `Finset.sum_le_sum` to aggregate inequalities and `Finset.exists_min_image` to select a minimizing rule. For source search try `rg 'exists_min_image' proofs/.lake/packages/mathlib/Mathlib`.

## Evidence and assumptions

1. **Compiled theorem.** Import it, check the exact statement, and prove the application satisfies its hypotheses. Add public results to [the entry point](ResearchLab.lean) and [audit](Audit.lean). The audit checks the three current results against Lean's standard `propext`, `Classical.choice` and `Quot.sound`. It rejects a new postulate or `sorryAx` in their dependencies.
2. **Published mathematical argument.** Cite the edition, theorem or page, variables and assumptions. If the result has no compatible formalization, pass its statement as an explicit hypothesis to a conditional theorem. Label the conclusion conditional. A citation does not discharge a Lean proof obligation.
3. **Empirical premise.** Link the data release, calibration and sensitivity check. A theorem can establish what follows from a demand curve without establishing that the curve fits.

For economics, search [Econlib](https://github.com/danlyng/Econlib) for preferences, risk and equilibrium and [EconCSLib](https://github.com/gametheoryinlean/EconCSLib) for games, voting and mechanism design. Their default toolchains differed from this project's at review. These are reading leads. Before adding a dependency check its license, revision, theorem assumptions and axiom dependencies in a compatible build.
