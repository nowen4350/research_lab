import Lean
import Studies.SoyCalendar

open Lean Elab Command Studies.SoyCalendar

private def kg (j : Json) : CommandElabM Nat := do
  let .ok v := j.getNat? | throwError "Expected nonnegative kilograms"
  return v

private def groups (j : Json) : CommandElabM Groups := do
  let .ok a := j.getArr? | throwError "Expected three groups"
  let [u,b,r] := a.toList | throwError "Missing origin"
  return (← kg u, ← kg b, ← kg r)

private def year (data : Json) (key : String) : CommandElabM Year := do
  let .ok j := data.getObjVal? key | throwError "Missing {key}"
  let .ok a := j.getArr? | throwError "Expected three periods"
  let [m,c,s] := a.toList | throwError "Missing period"
  return (← groups m, ← groups c, ← groups s)

run_cmd do
  let raw ← IO.FS.readFile "../research/capital-worlds/calendar-flow.json"
  let .ok j := Json.parse raw | throwError "Invalid calendar table"
  unless (← year j "prior") == prior && (← year j "current") == current do
    throwError "Calendar inputs changed"
  logInfo "Checked 18 aggregate quantities used by the soybean application."

#print axioms ResearchLab.CalendarFlow.lower
#print axioms ResearchLab.CalendarFlow.attained
#print axioms Studies.SoyCalendar.us_fall
#print axioms Studies.SoyCalendar.conditioned
#print axioms Studies.SoyCalendar.shortfall_iff
