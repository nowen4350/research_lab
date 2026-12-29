import Lean
import Studies.ResponseBound

/-! Replay the public cost interval cover. Coefficients and the mass
in each cell come from the private Python replay. -/
open Lean Elab Command

private def field (j : Json) (k : String) : CommandElabM Json := do
  let .ok v := j.getObjVal? k | throwError "Missing field {k}"
  pure v

private def nat (j : Json) : CommandElabM Nat := do
  let .ok v := j.getNat? | throwError "Expected an unsigned integer"
  pure v

private def ratio (j : Json) (key : String) : CommandElabM (Nat × Nat) := do
  let .ok v := (← field j key).getStr? | throwError "Expected a ratio at {key}"
  let [a,b] := v.splitOn "/" | throwError "Invalid ratio"
  let some n := a.toNat? | throwError "Invalid numerator"
  let some d := b.toNat? | throwError "Invalid denominator"
  unless 0 < d do throwError "Zero denominator"
  pure (n,d)

private def verify (j : Json) (key : String) (strict : Bool) : CommandElabM Unit := do
  let row ← field j key
  let scale ← nat (← field row "mass")
  let (u,v) ← ratio row "upper"
  let (n,d) ← ratio row "reference"
  let .ok cells := (← field row "cells").getArr? | throwError "Missing cells"
  let mut left := #[0,1]
  let mut peak := 0
  for cell in cells do
    let .ok xs := cell.getArr? | throwError "Invalid cell"
    let [i,a,b,s] := xs.toList | throwError "Expected regime, bounds and weight"
    let k ← nat i
    let lo ← nat a
    let hi ← nat b
    let w ← nat s
    unless k < 2 && left[k]? == some lo && lo < hi && w ≤ scale do
      throwError "Gap or invalid score in {key}"
    left := left.set! k hi
    peak := max peak w
  unless 0 < scale && left == #[10^12,10^12] && peak*v == u*scale do
    throwError "Incomplete cover or maximum mismatch"
  unless (if strict then decide (u*d < n*v)
          else decide (10000*u*d < 10000*n*v + d*v)) do
    throwError "No certified comparison with the frozen control"
  logInfo m!"{key} covered by {cells.size} cells. Aggregate comparison checked."

run_cmd do
  let data ← IO.FS.readFile "../research/capital-worlds/response-bound.json"
  let .ok j := Json.parse data | throwError "Invalid upper bounds"
  verify j "both" true
  verify j "canada" false

#print axioms ResearchLab.RankEnvelope.contact
#print axioms ResearchLab.RankEnvelope.price
#print axioms Studies.ResponseBound.unsaturated
#print axioms Studies.ResponseBound.pair_contact
#print axioms Studies.ResponseBound.net_monotone
