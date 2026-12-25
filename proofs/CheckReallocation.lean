import Lean
import Studies.Reallocation

/-! Exact public inputs used in Studies.Reallocation. The separate Census
replay verifies all reference digests and rebuilds the underlying counts. -/
open Lean Elab Command

private def readStudy (name : String) : CommandElabM Json := do
  let data ← IO.FS.readFile ("../research/reallocation/" ++ name ++ ".json")
  let .ok j := Json.parse data | throwError "Invalid study JSON for {name}"
  pure j

private def field (j : Json) (path : String) : CommandElabM Json := do
  let mut v := j
  for k in path.splitOn "/" do
    let .ok child := v.getObjVal? k | throwError "Missing key {k} in {path}"
    v := child
  pure v

private def check [FromJson α] [BEq α] (j : Json) (path : String) (want : α) :
    CommandElabM Unit := do
  let .ok x := fromJson? (α := α) (← field j path) | throwError "Malformed {path}"
  unless x == want do throwError "Recheck study value at {path}"


/-- Check a decimal in the JSON without passing through binary floating point. -/
private def exactDecimal (j : Json) (path : String) (scale : Nat) (expected : Int) :
    CommandElabM Unit := do
  let .ok v := (← field j path).getNum? | throwError "Expected a number at {path}"
  unless v.mantissa * scale == expected * 10 ^ v.exponent do
    throwError "Wrong scaled value at {path}"

private def both (d : Json) (path : String) (items kg : Nat) : CommandElabM Unit := do
  check d (path.replace "UNIT" "NO") items
  check d (path.replace "UNIT" "KG") kg

run_cmd do
  let r ← readStudy "results"
  let f ← readStudy "forecasts"
  both f "predictions/general/coverage/UNIT_high" 2025 1769
  both r "primary/missing/UNIT_high" 13 11
  let b ← field r "primary/reports"
  both b "UNIT/high" 2012 1758
  both b "UNIT/below_half/n" 1077 919
  both b "UNIT/below_half/hits" 801 636
  both b "UNIT/persists/n" 801 636
  both b "UNIT/persists/hits" 673 485
  both b "UNIT/higher_value/hits" 190 106
  exactDecimal b "NO/mae_points/pooled" 1000000 20011529
  exactDecimal b "NO/mae_points/individual" 1000000 19462889
  exactDecimal b "KG/mae_points/unchanged" 1000000 20777224
  exactDecimal b "KG/mae_points/individual" 1000000 20780450
  let v ← field r "by_unit"
  both v "UNIT/quantities/demand_scaling/80/hits" 603 470
  both v "UNIT/quantities/demand_scaling/80/n" 1077 919
  both v "UNIT/origin/recoveries" 276 283
  both v "UNIT/origin/enough_at_separate_peaks" 348 363
  both v "UNIT/origin/counts/above_sum_required" 133 125
  both v "UNIT/origin/counts/observed_above_peak_required" 229 242
  both v "UNIT/origin/counts/still_half_if_quarter_interrupted" 111 153
  both v "UNIT/origin/counts/still_half_if_tenth_interrupted" 198 225
  both v "UNIT/stress/later_double/enough" 49 69
  both v "UNIT/valuation/prior_unit_values_suffice" 132 45
  both v "UNIT/valuation/prior_suffices_cap_200" 51 15

run_cmd do
  let r ← field (← readStudy "results") "outside_controls"
  let data ← IO.FS.readFile "../research/trade-stop/disruption.json"
  let .ok j := Json.parse data | throwError "Invalid trade study record"
  let d ← field j "goods/may_july/2025"
  for (code, vals, earlier) in [
      ("841510", [1108245, 2468610, 583240, 2164261], [1100215, 2454714, 583189, 2162493]),
      ("841430", [1457104, 6451254, 877314, 6435822], [1468261, 6455722, 879555, 6438071])] do
    for k in ["2024/#/china","2024/#/total","2025/#/china","2025/#/total"], n in vals do
      check r (k.replace "#" code) n
    for k in ["named_base","base","named_after","after"], n in earlier do
      check d (code ++ "/" ++ k) n

run_cmd do
  let d ← field (← readStudy "historical") "windows/2025/units"
  for (key, n, k) in [
      ("matched", [175547, 3363360], [421, 13930]),
      ("same_lines_without_size", [457, 38220], [-2, 315]),
      ("including_size", [32, 2580], [0, 105])] do
    check d ("NO/alternatives/" ++ key ++ "/difference_exact") (n : List Int)
    check d ("KG/alternatives/" ++ key ++ "/difference_exact") (k : List Int)

open Studies.Reallocation

run_cmd do
  let h ← field (← readStudy "historical") "windows"
  for (unit, periods) in
    [("NO", earlierItems ++ [items]), ("KG", earlierMass ++ [mass])] do
    unless periods.length == 11 do throwError "Check all eleven windows"
    for freq in periods, i in [:11] do
      let k := toString (2015+i) ++ "/units/" ++ unit ++ "/"
      check h (k ++ "high") freq.high
      check h (k ++ "missing") freq.missing
      check h (k ++ "shock") freq.large
      check h (k ++ "joint") freq.joint
  logInfo "Checked 11 rolling windows in two units, value, coverage and origin comparisons"
