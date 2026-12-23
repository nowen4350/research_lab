import Lean
import Studies.DataCenters

/- Recheck the published *application* against its numeric inputs. Read this file
   afresh at verification time. No measurements enter the proof library. -/
open Lean Elab Command Finset

run_cmd do
  let path := "../research/data-centers/operator-results.json"
  let .ok raw := Json.parse (← IO.FS.readFile path)
    | throwError "Could not read the operator results"
  let values : Except String (Nat × Nat × Nat) := do
    let tx ← (← raw.getObjVal? "ercot").getObjVal? "approved_loads_nov_2026"
    return (← tx.getObjValAs? Nat "sum_of_peaks_mw", ← tx.getObjValAs? Nat "hours",
      ← tx.getObjValAs? Nat "energy_ceiling_mwh")
  let .ok (mw, n, mwh) := values | throwError "Expected integer MW, hours and MWh"
  unless n == 721 do throwError "Expected the local November scenario of 721 hours"
  let power := Syntax.mkNumLit (toString mw)
  let hours := Syntax.mkNumLit (toString n)
  let energy := Syntax.mkNumLit (toString mwh)
  -- Only decoded Nat literals can enter this term. Check both the hypothesis
  -- of the imported theorem and its conclusion for the published month.
  elabCommand (← `(example (sites : Finset ℕ) (peak : ℕ → ℝ) (draw : ℕ → ℕ → ℝ)
      (bound : ∀ i ∈ sites, ∀ t < ($hours : ℕ), draw i t ≤ peak i)
      (reported : ∑ i ∈ sites, peak i = ($power : ℝ)) :
      (∀ t < ($hours : ℕ), ∑ i ∈ sites, draw i t ≤ ($power : ℝ)) ∧
      (∑ t ∈ range ($hours : ℕ), ∑ i ∈ sites, draw i t) ≤ ($energy : ℝ) := by
    have h := Studies.DataCenters.november_peak_bound $hours sites peak draw bound reported
    refine ⟨h.1, h.2.trans_eq ?_⟩
    norm_num [nsmul_eq_mul]))
  unless (← MonadLog.hasErrors) do
    logInfo m!"Checked the peak bound for {mw} MW, {n} hours and {mwh} MWh"
