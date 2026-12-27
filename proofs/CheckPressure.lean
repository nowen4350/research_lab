import Lean
import Studies.WarningBlend
import Studies.AdjustedWarnings
import Studies.Copper
import Studies.Cargo

open Lean Elab Command

private def compareRows (file : String) (rows : List (String × List Nat))
    (count : Nat) : CommandElabM Unit := do
  let path := "../research/material-pressure/" ++ file ++ ".json"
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
  compareRows "pressure" Studies.WarningBlend.comparison 10
  compareRows "prior" Studies.AdjustedWarnings.comparison 4
  compareRows "copper" Studies.Copper.comparison 5
  compareRows "cargo" Studies.Cargo.comparison 9

#check Studies.WarningBlend.log_optimum
#check Studies.WarningBlend.brier_optimum
#check Studies.AdjustedWarnings.observed
#check Studies.AdjustedWarnings.missing_metals
#check Studies.Copper.threshold
#check Studies.Copper.calendar
#check Studies.Copper.retirement
#check Studies.Cargo.gap
#check Studies.Cargo.open_range
#check Studies.Cargo.controls
