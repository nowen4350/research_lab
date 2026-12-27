import Lean
import Studies.Forum

open Lean Elab Command Studies.Forum

run_cmd do
  let .ok data := Json.parse (← IO.FS.readFile "../research/leverage/forum-results.json")
    | throwError "Missing forum results"
  let .ok cells := data.getObjValAs? (List Nat) "basis_points"
    | throwError "Missing survey margins"
  unless shares == cells do throwError "Check Q11, Q7 and Q5 shares"
  logInfo "Matched three survey margins, distinct from the game parameters"

#check Studies.Forum.majority
#check Studies.Forum.overlap
#check Studies.Forum.opposite
#check Studies.Forum.same_participation
