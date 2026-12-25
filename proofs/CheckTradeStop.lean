import Lean
import Studies.CapacityChoice
import Studies.CoolingMix
import Studies.EnergyChanges
import Studies.ImportCalendar
import Studies.OrderLimits
import Studies.OrderRules
import Studies.ThaiClock
import Studies.TradeSpread

/-! Tie numerical constants to the public records. Data replay separately
checks extraction, witness feasibility and the provenance of those records. -/

open Lean Elab Command
open Studies

private def readStudy (name : String) : CommandElabM Json := do
  let data ← IO.FS.readFile ("../research/trade-stop/" ++ name ++ ".json")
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

run_cmd do
  let d ← readStudy "disruption"
  let c ← readStudy "cooling"
  unless ImportCalendar.monthly.length == 10 do throwError "Ten months expected"
  for x in ImportCalendar.monthly, i in [:10] do
    let key := "goods/monthly/841510/" ++ toString (202601+i)
    let .ok (v : List Nat) := fromJson? (← field d key) | throwError "Invalid {key}"
    unless v.length == 3 && v.take 2 == [x.1,x.2] do throwError "Monthly counts at {key}"
  check c "841510/2026/expand_25_march/orders" 8456127
  check c "841510/2026/expand_25_march/arrivals" 8779878
  check c "841510/2026/expand_25_march/missed" 161250
  check c "841510/2026/direct/extra_contract_per_month_after_lag" 164324

run_cmd do
  let s ← readStudy "tariff"
  let q ← field s "seasonal/2026/2026"
  check q "window_sales_nov_sep" (ThaiClock.november :: ThaiClock.series.map (·.incoming))
  check q "arrivals" (ThaiClock.series.map (·.demand))
  check q "min_permille" 920
  check q "limit/919/demand_in_set" 4086489
  check q "limit/919/sales_available" 4082564
  check q "limit/750/minimum_short" 957530
  check q "limit/750/sales_available" 4244542
  check q "limit/750/demand_in_set" 5202072
  check s "periods/2026-10/self/TH" 5308327
  unless FiveClasses.classes.length == 5 do throwError "Five classes expected"
  for name in ["3040","3060","3080","6000","9000"], months in FiveClasses.classes do
    check s ("ten_month_classes_2026/841510" ++ name) (months.map fun x => [x.1,x.2])
    check s ("shocks/2026/delayed_minimum_stock_by_code/841510" ++ name)
      (ResearchLab.Replacement.reserve (FiveClasses.ramp months))
  check s "shocks/2026/delayed_minimum_stock_all" 161250
  check s "shocks/2026/delayed_minimum_stock_separate" 488535
  for i in [:10] do
    let t := FiveClasses.classes.map (·[i]!)
    unless ((t.map Prod.fst).sum,(t.map Prod.snd).sum) == ImportCalendar.monthly[i]! do
      throwError "Inconsistent classes at {i}"

run_cmd do
  let d ← readStudy "disruption"
  check d "gas/windows/early/base" 1520503565
  check d "gas/windows/early/after" 1344478146
  check d "gas/windows/late/base" 1356006310
  check d "gas/windows/late/after" 1175238416
  let g ← readStudy "gas_quality"
  check g "spanish_balance/2026-08/lng" 64951200
  check g "lagged_reporting_gj/minimum_added_to_improve" 23785968
  check g "lagged_reporting_gj/minimum_added_to_reach_95" 112967579
  check g "lagged_reporting_gj/maximum_unreported_2025_lng_for_improvement_with_es" 46554778
  let o ← readStudy "iran"
  let b ← field o "nine_months_mb"
  exactDecimal b "gulf_loss" 1000 2553106
  exactDecimal b "elsewhere" 1000 374804
  exactDecimal b "supply_gap" 1000 2178302
  exactDecimal b "actual_draw" 1000 461617
  exactDecimal b "planned_build" 1000 593312
  exactDecimal b "lower_use" 1000 1123373
  exactDecimal o "observed_stock_check_mb/2026-11/iea_observed_draw" 1000 500000
  exactDecimal o "observed_stock_check_mb/2026-10/iea_observed_draw" 1000 462000
  exactDecimal o "draw_sensitivity/half_use_cutoff_mb" 1000 495839

run_cmd do
  let m ← readStudy "molecules"
  for k in ["A","B"], a in [1,0] do
    let tab ← field m ("factories/" ++ k ++ "/1000000")
    check tab "appliances" 1000000
    exactDecimal tab "bill_t/copper" 1 (CoolingMix.copper a (1-a))
    exactDecimal tab "bill_t/steel" 1 (CoolingMix.steel a (1-a))
  exactDecimal m "factories/A/1000000/bill_t/aluminium" 1 3300
  check m "equations/calcination/mg_per_as_written" 156006
  check m "equations/electrolysis/mg_per_as_written" 239955
  let tab ← field m "mix"
  check tab "new_order" 1000000
  check tab "limit_g/copper" 6400000000
  check tab "limit_g/steel" 10000000000
  check tab "joint/units" 998700
  check tab "same_copper_budget/wiring_g" [940,1030]
  check tab "same_copper_budget/share_pct/100/units" 888911
  check tab "same_copper_budget/share_pct/100/a_interval" [680598,680604]
  check tab "joint/a_interval" [529407,529409]
  check tab "one_input_relief_g/copper" 10114320
  check tab "one_input_relief_g/steel" 73751750

run_cmd do
  let k ← field (← readStudy "refiners") "korea/tenths_pct"
  check k "exports" EnergyChanges.volume
  check k "value" EnergyChanges.reportedValue
  let bounds ← field (← readStudy "market") "order_bounds"
  check bounds "scale" 1000000000000
  check bounds "cases/US_direct_C28/rounds" 44
  check bounds "cases/CN_direct_C28/rounds" 60
  check bounds "cases/US_direct_C28/ratios/C28" [OrderLimits.machinery, 1808156269033]
  check bounds "cases/CN_direct_C28/new_thousand_units/T" [OrderLimits.households, 59617463468567]
  check (← readStudy "plant") "us/2026Q3/emergency/selected/3334/tenths" OrderLimits.utilization
  let m ← field (← readStudy "market") "2024/certified_ppb"
  for key in ["US_0/aggregate","US_0/qualified","US_25/qualified"],
      b in [TradeSpread.flexible,TradeSpread.limited,TradeSpread.further] do
    check m key [b.1,b.2]
  let game ← field (← readStudy "investment") "stress_continuations"
  check game "base/receiver" (ResearchLab.Reservation.value CapacityChoice.base)
  check game "partial/receiver" (ResearchLab.Reservation.value CapacityChoice.partialCover)
  check game "strong/receiver" (ResearchLab.Reservation.value CapacityChoice.fullCover)
  logInfo "Checked trade data, five classes, Thai eligibility, gas, oil, materials, allocation and game"
