import Lean
import Studies.Payments
import Studies.Markets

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
  compareRows "payments" Studies.Payments.comparison 11
  compareRows "markets" Studies.Markets.comparison 5

#check Studies.Payments.share
#check Studies.Payments.american
#check Studies.Payments.extremes
#check Studies.Payments.execution
#check Studies.Payments.affiliated_execution
#check Studies.Payments.rights
#check Studies.Payments.rights_rounded
#check Studies.Payments.majority
#check Studies.Payments.publishers
#check Studies.Markets.calls
#check Studies.Markets.moves
#check Studies.Markets.amount
#check Studies.Markets.still_loses
#check Studies.Markets.blocked
#check ResearchLab.MarketOverlap.exposure
#check ResearchLab.MarketOverlap.stability
#check ResearchLab.MarketOverlap.verified
#check ResearchLab.CrossBorder.accounts
#check ResearchLab.CrossBorder.replace_iff
