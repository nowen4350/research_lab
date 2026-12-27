import Lean
import Studies.Autonomy

open Lean Elab Command Studies.Autonomy

run_cmd do
  let .ok data := Json.parse (← IO.FS.readFile "../research/productive-capacity/autonomy.json")
    | throwError "Missing or invalid simulation results"
  let .ok rows := data.getObjVal? "certificates"
    | throwError "Missing certificate rows"
  let .ok fields := rows.getObj? | throwError "Expected comparison names"
  unless fields.size = comparison.length ∧ fields.size = 10 do
    throwError "Check the number of comparisons"
  for (name, expected) in comparison do
    let .ok actual := rows.getObjValAs? (List Nat) name
      | throwError "Missing or invalid comparison {name}"
    unless actual == expected do
      throwError "Recheck stock, replenishment, order or scores for {name}"
  logInfo "Matched 10 capacity, score, price and line-time comparisons"

#check identical
#check test_size
#check ten
#check unavoidable
#check tight
#check outlier
#check ResearchLab.Autonomy.separates
#check ResearchLab.Autonomy.cheaper_quote
#check ResearchLab.Autonomy.parity
#check bids
#check latency
