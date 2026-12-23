import Lean
import Mathlib.Tactic.NormNum
import Studies.GpuRentals

/- Apply the revenue theorem to the archived B300 sums in cents. The price
   extractor separately checks the dates and the signs of all daily values. -/
open Lean Elab Command Finset

run_cmd do
  let path := "../research/data-centers/rental-results.json"
  let .ok raw := Json.parse (← IO.FS.readFile path)
    | throwError "Could not read the rental results"
  let values : Except String (Nat × Nat × Nat × Nat × Nat) := do
    let b ← (← raw.getObjVal? "markets").getObjVal? "B300"
    let s ← raw.getObjVal? "b300_scenario"
    let [_, prior, latest] ← b.getObjValAs? (List Nat) "sum_daily_cents"
      | throw "Expected three windows"
    let n ← raw.getObjValAs? Nat "days_per_window"
    let old ← s.getObjValAs? Nat "old_daily_hours"
    let limit ← s.getObjValAs? Nat "daily_limit"
    unless n == 30 && old == 90 && limit == 100 do throw "Unexpected scenario"
    unless (← s.getObjValAs? Nat "target_cents") == prior * old &&
           (← s.getObjValAs? Nat "maximum_cents") == latest * limit &&
           !(← s.getObjValAs? Bool "can_match") do throw "Inconsistent revenue calculation"
    return (n, prior, latest, old, limit)
  let .ok (n, prior, latest, old, limit) := values
    | throwError "Check settlement windows and scenario"
  let days := Syntax.mkNumLit (toString n)
  let before := Syntax.mkNumLit (toString prior)
  let after := Syntax.mkNumLit (toString latest)
  let billed := Syntax.mkNumLit (toString old)
  let cap := Syntax.mkNumLit (toString limit)
  elabCommand (← `(example (price : ℕ → ℝ) (hp : ∀ d ∈ range $days, 0 ≤ price d)
      (total : ∑ d ∈ range $days, price d = ($after : ℝ)) :
      ¬ ∃ paid : ℕ → ℝ, (∀ d ∈ range $days, 0 ≤ paid d ∧ paid d ≤ ($cap : ℝ)) ∧
        ($before : ℝ) * $billed ≤ ∑ d ∈ range $days, price d * paid d := by
    rw [Studies.DataCenters.spot_revenue_iff _ _ _ _ hp (by norm_num), total]
    norm_num))
  unless (← MonadLog.hasErrors) do
    logInfo m!"Checked {n} days at {limit} GPU-hours/day, {prior * old} > {latest * limit} cents"
