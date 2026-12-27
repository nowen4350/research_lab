import Lean
import Studies.Vintage
import Studies.RobotTrade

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
  compareRows "vintage" Studies.Vintage.comparison 11
  compareRows "robot-trade" Studies.RobotTrade.comparison 3

open Studies.Vintage

#check age_order
#check all_gains
#check one_way
#check split_orders
#check three_rules
#check reversed
#check two_countries
#check band
#check eligibility
#check sourcing
#check ResearchLab.Vintage.sufficient
#check ResearchLab.Reclassification.sharp
#check Studies.RobotTrade.minimum
#check Studies.RobotTrade.unpaired
#check Studies.RobotTrade.china
#check Studies.RobotTrade.accounting
