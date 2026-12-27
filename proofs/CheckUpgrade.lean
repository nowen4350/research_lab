import Lean
import Studies.UpgradeOrder

open Lean Elab Command

private def compareRows (file : String) (rows : List (String × List Nat))
    (count : Nat) : CommandElabM Unit := do
  let path := "../research/capital-worlds/" ++ file ++ ".json"
  let .ok data := Json.parse (← IO.FS.readFile path)
    | throwError "Missing or invalid results for {file}"
  let .ok records := data.getObjVal? "certificates" | throwError "Missing certificate rows"
  let .ok fields := records.getObj? | throwError "Expected comparison names"
  unless fields.size = rows.length ∧ fields.size = count do
    throwError "Check number of comparisons for {file}"
  for (name, expected) in rows do
    let .ok actual := records.getObjValAs? (List Nat) name
      | throwError "Missing or invalid comparison {name}"
    unless actual == expected do throwError "Recheck quantities for {file}, {name}"
  logInfo m!"Matched {count} comparisons in {file}"


run_cmd do
  compareRows "first-upgrade" Studies.UpgradeOrder.comparison 11

#check ResearchLab.FirstMove.factor
#check ResearchLab.FirstMove.reluctant
#check ResearchLab.FirstMove.square
#check ResearchLab.FirstMove.refusal_band
#check ResearchLab.FirstMove.phased
#check ResearchLab.FirstMove.indifferent
#check ResearchLab.FirstMove.decline
#check ResearchLab.FirstMove.one_starts
#check ResearchLab.FirstMove.no_second_root
#check ResearchLab.FirstMove.mix
#check ResearchLab.FirstMove.payment
#check Studies.UpgradeOrder.shares
#check Studies.UpgradeOrder.coefficients
#check Studies.UpgradeOrder.central
#check Studies.UpgradeOrder.integer_window
#check Studies.UpgradeOrder.opening
#check Studies.UpgradeOrder.sensitivity
