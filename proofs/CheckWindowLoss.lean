import Lean
import Studies.WindowLoss

open Lean Elab Command Studies.WindowLoss

run_cmd do
  let .ok data := Json.parse (← IO.FS.readFile "../research/decision-cases/window-results.json")
    | throwError "Missing window results"
  let .ok tests := data.getObjVal? "deadlines" | throwError "Missing deadline tests"
  let .ok path := tests.getObjVal? "ytd" | throwError "Missing Census comparison"
  let .ok rows := path.getObjValAs? (List Json) "through_month" | throwError "Missing months"
  let .ok xs := rows.mapM (fun r => do
      let pool ← r.getObjValAs? Nat "exposed_pool"
      let gain ← r.getObjValAs? Nat "outside_gain"
      pure (pool,gain)) | throwError "Invalid pool or gain"
  let .ok ys := path.getObjValAs? (List Nat) "stock_at_6_percent"
    | throwError "Missing loss scenarios"
  unless xs == months ∧ ys == levels do
    throwError "Check ten months and three stock requirements"
  logInfo "Matched 20 cumulative quantities and three stock requirements"

#check Studies.WindowLoss.protect
#check Studies.WindowLoss.alternatives
