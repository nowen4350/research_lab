import Lean
import Studies.GrantDepth

/-! Check the public aggregates used by the grant audit. Subset membership
and row weights are checked in the private replay. -/
open Lean Elab Command Studies.GrantDepth

private def field (j : Json) (k : String) : CommandElabM Json := do
  let .ok v := j.getObjVal? k | throwError "Missing field {k}"
  pure v

private def intField (j : Json) (k : String) : CommandElabM Int := do
  let .ok v := (← field j k).getInt? | throwError "Expected an integer at {k}"
  pure v

run_cmd do
  let data ← IO.FS.readFile "../research/capital-worlds/grant-depth.json"
  let .ok j := Json.parse data | throwError "Invalid grant summary"
  for (key, r) in [("1", first), ("2", second)] do
    let t ← field j key
    unless (← intField t "unread") == (r.unread : Int) &&
        (← intField t "minimum_score") == r.low &&
        (← intField t "least_weight") == r.smallest &&
        (← intField t "witness_sum") == r.subtotal do
      throwError "Grant depth witness changed on list {key}"
  logInfo "Verified two score endpoints, least weights, subset sums and audit depths."

#print axioms ResearchLab.QueryDepth.worst_case
#print axioms ResearchLab.QueryDepth.count_bound
#print axioms ResearchLab.QueryDepth.refusal
#print axioms Studies.GrantDepth.reorient
#print axioms Studies.GrantDepth.exact_depth
