import Lean
import Studies.CivilReserve

open Lean Elab Command

run_cmd do
  let path := "../research/trade-stop/civil-reserve.json"
  let .ok json := Json.parse (← IO.FS.readFile path) | throwError "Missing civilian reserve file"
  let .ok cut := json.getObjVal? "cut" | throwError "No US cut"
  let .ok sums := cut.getObjValAs? (List Nat) "sums" | throwError "Invalid cut"
  unless sums == Studies.CivilReserve.sums do throwError "Recompute the reserve bound"
  logInfo m!"Matched {sums.length} weighted totals for the civilian reserve"

#print axioms ResearchLab.CivilReserve.bound
#print axioms Studies.CivilReserve.threshold
