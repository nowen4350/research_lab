import Lean
import Studies.FirmIntent
import Studies.ShopFloor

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
  compareRows "firm-outcomes" (Studies.FirmIntent.comparison ++ Studies.ShopFloor.comparison) 13

#check ResearchLab.PanelEvidence.shrink
#check ResearchLab.PanelEvidence.unique_minimum
#check ResearchLab.PanelEvidence.crossover
#check ResearchLab.PanelEvidence.absolute
#check ResearchLab.PanelEvidence.attained
#check ResearchLab.PanelEvidence.squared
#check ResearchLab.PanelEvidence.union_bounds
#check Studies.FirmIntent.horizons
#check Studies.FirmIntent.missing
#check Studies.FirmIntent.bias
#check Studies.FirmIntent.ratio
#check Studies.FirmIntent.tipping
#check Studies.FirmIntent.transfer
#check Studies.FirmIntent.robust
#check Studies.ShopFloor.audit
#check Studies.ShopFloor.floor
#check Studies.ShopFloor.every
#check Studies.ShopFloor.planning
#check Studies.ShopFloor.price
#check Studies.ShopFloor.bridge
