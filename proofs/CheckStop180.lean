import Lean
import Studies.ExportPause

open Lean Elab Command Studies.ExportPause

run_cmd do
  let .ok data := Json.parse (← IO.FS.readFile "../research/trade-stop/stop180-rates.json")
    | throwError "Missing or invalid schedules"
  let .ok rows := data.getObjVal? "rows"
    | throwError "Expected integer schedules"
  let .ok fields := rows.getObj? | throwError "Expected order names"
  unless fields.size = certificates.length ∧ fields.size = 13 do
    throwError "Check the number of cases"
  for (name, order) in certificates do
    let .ok inputs := rows.getObjValAs? (List Nat) name
      | throwError "Bad schedule {name}"
    unless inputs == order.stamp && order.delay ≤ 180 && order.scale > 0 do
      throwError "Check rates, stock, day, scale or loss for {name}"
  logInfo "Matched 13 daily schedules and exact losses to integer inputs"

#check Order.test
#check solar_deadline
#check solar_half
#check battery_deadline
#check late_supply
#check half_award
#check direct_ten_percent
#check abrasive_third
