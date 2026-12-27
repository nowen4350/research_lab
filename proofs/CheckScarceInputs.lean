import Lean
import Studies.ScarceInputs

open Lean Elab Command Studies.ScarceInputs

run_cmd do
  let .ok data := Json.parse (← IO.FS.readFile "../research/productive-capacity/scarce180.json")
    | throwError "Missing or invalid scarcity results"
  let .ok rows := data.getObjVal? "certificates"
    | throwError "Missing certificate rows"
  let .ok fields := rows.getObj? | throwError "Expected comparison names"
  unless fields.size = comparison.length ∧ fields.size = 8 do
    throwError "Check the number of comparisons"
  for (name, expected) in comparison do
    let .ok actual := rows.getObjValAs? (List Nat) name
      | throwError "Invalid input {name}"
    unless actual == expected do
      throwError "Recheck supplied quantities, values or choices for {name}"
  logInfo "Matched 8 input and result rows for capacity, workflow and bargaining comparisons"

#check no_purchase
#check target
#check optimal
#check reversal
#check three_responses
#check materials
