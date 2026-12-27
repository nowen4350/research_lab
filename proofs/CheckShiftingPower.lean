import Lean
import ResearchLab.Economics.ShiftingPower

open Lean Elab Command ResearchLab.ShiftingPower

/-- The first eight fields are scenario choices. Compute all three outputs. -/
private def row (d u c l h a b : Int) : List Int :=
  let x := quote d u c l h a b
  let m := mass 20 d u c l h a b x
  [20, d, u, c, l, h, a, b, x, m, d * minimum d u c l h a b]

run_cmd do
  let path := "../research/leverage/shifting.json"
  let .ok data := Json.parse (← IO.FS.readFile path) | throwError "Bad game record"
  let .ok table := data.getObjVal? "certificates" | throwError "Missing certificates"
  let .ok fields := table.getObj? | throwError "Bad table"
  let rows := [
    ("slow", row 8 0 0 1 9 1 1), ("middle", row 6 0 0 1 9 1 1),
    ("fast", row 2 0 0 1 9 1 1), ("bond", row 6 1 1 1 9 1 1),
    ("short", row 6 1 0 1 9 1 1), ("known", row 6 0 0 9 9 1 1),
    ("low_report", row 6 0 0 1 9 3 1), ("high_report", row 6 0 0 1 9 1 3)]
  unless fields.size = rows.length ∧ fields.size = 8 do throwError "Wrong certificate count"
  for (name, expected) in rows do
    let .ok actual := table.getObjValAs? (List Int) name | throwError "Missing row {name}"
    unless actual == expected do throwError "Recheck {name}"
  logInfo m!"Matched {fields.size} price, veto weight and loss comparisons"

#print axioms ResearchLab.ShiftingPower.optimal
#print axioms ResearchLab.ShiftingPower.affordable
