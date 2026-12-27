import Lean
import Studies.CoolingMix

open Lean Elab Command Studies.CoolingMix

/-! Match all posterior tails and all maximizing menus to the exact strip score.
Python independently checks every subset against the two physical bills. -/
run_cmd do
  let .ok raw := Json.parse (← IO.FS.readFile "../research/trade-stop/commitment.json")
    | throwError "Invalid decision record"
  let ts := (List.range 8).map (· + 2)
  for (key, value) in [("tails", toJson (ts.map tailMass)), ("mixes", toJson (ts.map mixAt)),
                       ("weights", toJson ((List.range 17).map (fun i => lotWeight (i+2)))),
                       ("guarded", toJson (score guarded 17)),
                       ("total", toJson (tailMass 2 ^ 2))] do
    unless (raw.getObjVal? key).toOption == some value do throwError "Recheck {key}"
  let .ok rows := raw.getObjVal? "menus" >>= Json.getArr? | throwError "Missing menus"
  unless rows.size == 8 do throwError "Expected eight menu sizes"
  for row in rows, n in [1:9] do
    let .ok menus := row.getObjValAs? (List (List Nat)) "menus" | throwError "Invalid menu"
    let .ok mass := row.getObjValAs? Nat "mass" | throwError "Invalid mass"
    unless !menus.isEmpty && menus.all (fun xs =>
      xs.length == n && xs.all ts.contains && xs == xs.mergeSort && xs == xs.eraseDups &&
      stripMass xs 0 == mass) do throwError "Recheck menu size {n}"
  logInfo "Matched 17 weights, eight tails, eight mixes, menu scores and guarded score"

#check three_bound
#check first_four
#check one_report
#check cancellable
#check Studies.CoolingMix.copper_optimal
#check Studies.CoolingMix.guarded_optimal
