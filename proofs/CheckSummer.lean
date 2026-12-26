import Lean
import Studies.GasCalendar

/-! The public check reads aggregates. With --run the private replay sends
only dated quantity pairs and expected answers over stdin. No daily series
is needed to compile the theorems. -/
open Lean Elab Command
open ResearchLab.DatedSupply Studies.GasCalendar

private def pathValue (j : Json) (path : String) : Except String Nat := do
  let mut v := j
  for k in path.splitOn "/" do
    v ← v.getObjVal? k
  v.getNat?

private def requireValue (j : Json) (path : String) (n : Nat) : CommandElabM Unit := do
  let .ok v := pathValue j path | throwError "Missing quantity {path}"
  unless v == n do throwError "Check quantity {path}"

run_cmd do
  let raw ← IO.FS.readFile "../research/advantage/summer-result.json"
  let .ok j := Json.parse raw | throwError "Bad summer report"
  requireValue j "loads/2022/P/available" published
  requireValue j "loads/2022/S/available" contingency
  requireValue j "loads/2022/P/order" 2253500000
  requireValue j "loads/2022/P/miss" gap
  requireValue j "loads/2022/S/miss" 0
  requireValue j "loads/2022/peak" 31500000
  requireValue j "loads/2022/july" july
  requireValue j "loads/2022/july_low" 19200000
  requireValue j "loads/2021/peak" 65000000
  requireValue j "loads/2021/P/order" 4260900000
  requireValue j "comparison/2021/first_quarter" 10518800000
  requireValue j "comparison/2022/first_quarter" 4906200000
  requireValue j "comparison/2021/april_to_cut" 2607700000
  requireValue j "comparison/2022/april_to_cut" 1367000000
  requireValue j "entry/july/min" 19252701
  requireValue j "entry/july/total" 727541351
  requireValue j "upstream/estonian_exit/min" 19414310036
  requireValue j "upstream/entry_0/order" (1000 * 727541351)
  requireValue j "upstream/entry_0/available" (1000 * 910214682)
  requireValue j "upstream/entry_0/miss" (1000 * 378830683)
  requireValue j "upstream/entry_0/opening" (1000 * 202528913)
  requireValue j "upstream/entry_0/capacity" (1000 * 327371761)
  logInfo "Checked 22 summer load, flow and inventory values"

private def inspectDays (raw : String) : Except String Unit := do
  let table ← (← Json.parse raw).getObj?
  unless table.size == 24 do throw "Expected 24 calendars"
  let mut count := 0
  for (key, row) in table.toList do
    let pairs ← fromJson? (α := List (Nat × Nat)) (← row.getObjVal? "days")
    let ds := pairs.map fun (x,y) => Day.mk x y
    unless ds.length == (if key.startsWith "border/" then 31 else 92) do
      throw ("Unexpected horizon " ++ key)
    count := count + ds.length
    let r ← row.getObjVal? "result"
    let demand ← pathValue r "order"
    let loss ← pathValue r "miss"
    let s ← pathValue r "opening"
    let k ← pathValue r "capacity"
    unless total ds == demand && miss 0 ds 0 == loss && paired ds + loss == demand &&
        opening ds == s && size ds == k && miss k ds s == 0 && miss demand ds 0 == s do
      throw ("Recheck daily paths " ++ key)
  unless count == 1842 do throw "Wrong number of daily pairs"

def main : IO Unit := do
  match inspectDays (← (← IO.getStdin).readToEnd) with
  | .error e => throw (IO.userError e)
  | .ok _ => IO.println "Lean matched 24 calendars, 1,842 daily pairs and inventory thresholds"
