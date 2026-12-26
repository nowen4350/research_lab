import Lean
import Studies.CapacityChoice
import Studies.BackupMenu
import Studies.Survival
import Studies.CapitalShift
import Studies.PermitPilot
import Studies.SolarPower

/-! Connect the public aggregates to the numerical applications. Raw
archives and the licensing digest are checked separately by Python. -/
open Lean Elab Command

private def readStudy (name : String) : CommandElabM Json := do
  let data ← IO.FS.readFile ("../research/advantage/" ++ name ++ ".json")
  let .ok j := Json.parse data | throwError "Invalid study JSON for {name}"
  pure j

private def field (j : Json) (path : String) : CommandElabM Json := do
  let mut v := j
  for k in path.splitOn "/" do
    let get := match v, k.toNat? with
      | .arr _, some index => v.getArrVal? index
      | _, _ => v.getObjVal? k
    let .ok child := get | throwError "Missing field {k} in {path}"
    v := child
  pure v

private def check [FromJson α] [BEq α] (j : Json) (path : String) (want : α) :
    CommandElabM Unit := do
  let .ok x := fromJson? (α := α) (← field j path) | throwError "Malformed {path}"
  unless x == want do throwError "Recheck study value at {path}"


private def watts (j : Json) (name : String) (u a v b : Nat) : CommandElabM Unit := do
  let p ← field j ("2022/markets/" ++ name ++ "/watts")
  check p "1/X" u
  check p "1/total" a
  check p "2/X" v
  check p "2/total" b

run_cmd do
  let pilot ← readStudy "pilot"
  watts pilot "PLEASANT HILL" 173372 893533 393264 1062330
  watts pilot "LAFAYETTE" 133859 839743 126757 725909
  watts pilot "BYRON" 102150 284655 7524 92500
  watts pilot "MENIFEE" 4260888 6855104 5610370 9823655
  watts pilot "TEMECULA" 1449265 3836653 2472261 6058545
  watts pilot "LAKE ELSINORE" 1888926 3201515 1719960 4413288
  watts pilot "STOCKTON" 3609489 10399089 4920878 12337691
  watts pilot "MANTECA" 2352796 5066716 3704478 6421705
  watts pilot "LATHROP" 688073 1147172 1162364 1690685
  check pilot "2022/exploration/pilots_pre_watts" [893533,6855104,10399089]
  check pilot "2022/decisions/X" true
  let s ← readStudy "stages"
  check s "2024/us_module" 23000
  check s "2025/us_module" 42000
  check s "2025/us_cell_rate" 20000
  check s "2025/indonesia_module" 8360
  let r ← readStudy "stages-result"
  check r "year/2024/outside_mw" [28000,57900,98400]
  check r "year/2025/outside_mw" [22700,90000,147967]
  check r "year/2024/bypass_mw" 14518
  check r "year/2025/bypass_mw" 14449
  check r "rates_2025/outside_mw_year" [48000,191000,441687]
  check r "rates_2025/double_wafer_gap_mw" 37518
  check r "gap_growth_threshold" "32100/49567"
  check r "imports/202412/modules/general_w" 54486963536
  check r "imports/202512/modules/general_w" 33082367566
  check r "imports/202412/cells/general_w" 14221500994
  check r "imports/202512/cells/general_w" 21721136229
  check r "imports/202512/arrivals/INDONESIA/watts" 13092955750

run_cmd do
  let r ← readStudy "bargain"
  check r "options" ["idle","bridge","shield"]
  check r "automation/0/fees/2" 16
  check r "automation/0/best" ["shield"]
  check r "automation/5/fees/2" 21
  check r "automation/5/best" ["bridge"]
  check r "steps/6/support/annual" "10"
  check r "steps/7/support/annual" "40"
  check r "steps/7/buyer_value" 35
  check r "steps/9/survive/annual" true
  check r "steps/7/survive/annual" false
  check r "steps/7/annual_line" true
  check r "slower/support/annual" "0"
  check r "faster/support/annual" "0"
  check r "steps/6/survive/divisible" false
  check r "shift/cutoffs" [3,4,41]
  logInfo "Checked nine city inputs, two production years, import flows and both games"

open Studies

example : BackupMenu.game 0 .none = CapacityChoice.base := rfl
example : BackupMenu.game 0 .bridge = CapacityChoice.partialCover := rfl
example : BackupMenu.game 0 .shield = CapacityChoice.fullCover := rfl
example : CapitalShift.contest 0 = Survival.exposed := rfl
example : CapitalShift.contest 6 = Survival.secure := rfl
example : CapitalShift.market = Survival.mixed 7 10 := rfl

run_cmd do
  let r ← field (← readStudy "bargain") "region"
  check r "examples/67" [64,99]
  check r "examples/102" [99,99]
  check r "examples/103" ([] : List Nat)
  check r "unknown_tolerance/0" [67,99]
  check r "unknown_tolerance/4" [63,99]
  logInfo "Checked the simultaneous share and deterrence region at both endpoints"
