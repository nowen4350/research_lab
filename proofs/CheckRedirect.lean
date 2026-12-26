import Lean
import Studies.Redirect

open Lean Elab Command Studies.Redirect

/-! Check the physical records independently of the Python matrix builder. -/
run_cmd do
  let .ok raw := Json.parse (← IO.FS.readFile "../research/trade-stop/tariff.json")
    | throwError "Invalid tariff input"
  let .ok table := raw.getObjVal? "ten_month_classes_2026" | throwError "No monthly records"
  unless importsByClass.length == 5 do throwError "Expected five classes"
  for code in ["3040","3060","3080","6000","9000"], series in importsByClass do
    let .ok pairs := table.getObjVal? ("841510" ++ code) | throwError "Missing class {code}"
    unless series.length == 10 && series.all (fun p => p.2 ≤ p.1) &&
        pairs == toJson (series.map (fun p => [p.1,p.2])) do
      throwError "World or China counts changed for {code}"
  let .ok doc := Json.parse (← IO.FS.readFile "../research/trade-stop/redirect.json")
    | throwError "Invalid LP results"
  let .ok reports := doc.getArr? | throwError "No LP reports"
  unless reports.size == 3 do throwError "Expected three lags"
  for r in reports, (lag,k,b) in [(0,85037,161250),(1,56438,246287),(2,46913,302725)] do
    for (field,n) in [("lag", lag),("pace", k),("floor", b)] do
      let .ok v := r.getObjVal? field | throwError "Missing {field}"
      unless v == toJson n do throwError "Recheck {field} for lag {lag}"
  logInfo "Matched 50 US total/China pairs and three LP thresholds"

#check lag0
#check lag1
#check lag2
