import Lean
import Studies.MagnetOption

open Lean Elab Command

run_cmd do
  let path := "../research/capital-worlds/magnet-results.json"
  let .ok json := Json.parse (← IO.FS.readFile path) | throwError "Missing magnet results"
  let .ok table := json.getObjVal? "certificate" | throwError "No campaign certificate"
  let .ok fields := table.getObj? | throwError "Not a certificate table"
  let expected := Studies.MagnetOption.rows
  unless fields.size == expected.length && fields.size > 0 do throwError "Wrong campaign menu"
  let mut n := 0
  for (name, values) in expected do
    let .ok supplied := table.getObjValAs? (List Nat) name | throwError "Invalid row {name}"
    unless supplied == values do throwError "Recheck {name} against the market replay"
    n := n + values.length
  logInfo m!"Matched {expected.length} rows and {n} integers for the shared campaign"

#print axioms ResearchLab.ExtraStock.bracket
#print axioms ResearchLab.ExtraStock.earlier
#print axioms ResearchLab.SlotOption.substitute
#print axioms ResearchLab.SlotOption.separated
#print axioms Studies.MagnetOption.intermediate
#print axioms Studies.MagnetOption.unique
#print axioms Studies.MagnetOption.reference
#print axioms Studies.MagnetOption.threshold
#print axioms Studies.MagnetOption.priced
