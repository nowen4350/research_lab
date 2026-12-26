import Lean
import Studies.Monitor

/-! Independently check the emitted path against the design relation, not the
candidate codes. Read the US gain from the earlier import totals as well. -/
open Lean Elab Command Studies.Monitor

private def readRecord (name : String) : CommandElabM Json := do
  let s ← IO.FS.readFile ("../research/reallocation/" ++ name ++ ".json")
  let .ok j := Json.parse s | throwError "Invalid {name} input"
  pure j

private def lookup (j : Json) (path : String) : CommandElabM Json := do
  let mut value := j
  for key in path.splitOn "/" do
    let .ok next := value.getObjVal? key | throwError "Missing {path}"
    value := next
  return value

run_cmd do
  let m ← readRecord "monitor"
  unless (← lookup m "design/source") == .str "N349107" &&
         (← lookup m "design/configuration") == .str "Acer Vero B7 B 277-G, Vietnam scenario" &&
         (← lookup m "design/matched_shipments") == .null do
    throwError "Revisit design scope or shipment evidence"
  for (p, i) in cellPath do
    let .ok inputs := (← lookup m ("design/inputs/" ++ p)).getArr?
      | throwError "No inputs for {p}"
    unless inputs.contains (.str i) do throwError "Missing design edge {p} to {i}"
  let pool := "china_to_vietnam/2025/"
  for (path, n) in [("us_gain", gain), ("stress/minimum_grams", minimumGrams),
                    (pool ++ "852491/units", driverUnits), (pool ++ "852491/kg", driverKg),
                    (pool ++ "852411/units", plainUnits), (pool ++ "852411/kg", plainKg)] do
    unless n > 0 && (← lookup m path) == toJson n do throwError "Revisit {path}"
  let us ← lookup (← readRecord "diversion") "annual/triangle/examples/852852"
  let .ok earlier := (← lookup us "before").getNat? | throwError "Missing prior count"
  unless (← lookup us "after") == toJson (earlier + gain) do throwError "US gain changed"
  logInfo m!"N349107 · verified {cellPath.length} design edges, two pools, mass floor and US gain"

#check Studies.Monitor.cells_needed
#check Studies.Monitor.cutoff
#check Studies.Monitor.cutoff_iff
#check Studies.Monitor.driver_range
#check Studies.Monitor.outside_threshold
