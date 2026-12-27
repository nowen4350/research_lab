import Lean
import Studies.WindowUnits

open Lean Elab Command Studies.WindowUnits

run_cmd do
  let .ok data := Json.parse (← IO.FS.readFile "../research/decision-cases/results.json")
    | throwError "Check the decision case results"
  let .ok cooling := data.getObjVal? "cooling" | throwError "Missing cooling audit"
  let .ok record := cooling.getObjVal? "capacity" | throwError "Missing AC comparison"
  let .ok cells := record.getObjValAs? (List (List Nat)) "cumulative"
    | throwError "Expected cumulative units"
  let .ok limits := record.getObjValAs? (List Nat) "stock"
    | throwError "Expected stock bounds"
  unless rows == cells ∧ thresholds == limits do
    throwError "Check three deadlines and three pooling assumptions"
  logInfo "Matched 30 physical input quantities and three stock thresholds"

#check Studies.WindowUnits.budget
#check Studies.WindowUnits.required
