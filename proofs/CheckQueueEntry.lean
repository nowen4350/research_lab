import Lean
import Studies.QueueEntry

open Lean Elab Command Studies.QueueEntry

run_cmd do
  let .ok data := Json.parse (← IO.FS.readFile "../research/productive-capacity/queue_entry.json")
    | throwError "Missing queue scores"
  for (name, expected) in [("full", full), ("energy", energy)] do
    let .ok cells := data.getObjValAs? (List Nat) name
      | throwError "Missing score margins"
    unless cells == expected do throwError "Changed margins for {name}"
  logInfo "Matched six counts across two project groups"

#print axioms ResearchLab.FreeEntry.solve
#print axioms Studies.QueueEntry.full_range
#print axioms Studies.QueueEntry.energy_range
#print axioms Studies.QueueEntry.endpoints_possible
#print axioms Studies.QueueEntry.entry_change
