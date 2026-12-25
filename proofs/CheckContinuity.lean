import Lean
import Studies.Agreement
import Studies.AnnualMass
import Studies.EffectiveCapital
import Studies.MirrorMass
import Studies.OrderBook
import Studies.ResidentSessions
import Studies.ResourceWarnings
import Studies.ShareAudit
import Studies.Vehicles

/-! Tie the empirical arguments of the study applications to the public
    replay. Raw observations are checked independently by the data replay. -/

open Lean Elab Command
open Studies

private def readStudy (name : String) : CommandElabM Json := do
  let data ← IO.FS.readFile ("../research/continuity/" ++ name ++ ".json")
  let .ok j := Json.parse data | throwError "Invalid study JSON for {name}"
  pure j

private def field (j : Json) (path : String) : CommandElabM Json := do
  let mut v := j
  for k in path.splitOn "/" do
    let .ok child := v.getObjVal? k | throwError "Missing key {k} in {path}"
    v := child
  pure v

private def num (j : Json) (path : String) : CommandElabM Nat := do
  let .ok n := (← field j path).getNat? | throwError "Expected integer at {path}"
  pure n

private def check [FromJson α] [BEq α] (j : Json) (path : String) (want : α) :
    CommandElabM Unit := do
  let .ok x := fromJson? (α := α) (← field j path) | throwError "Malformed {path}"
  unless x == want do throwError "Recheck study value at {path}"

private def bindCells (j : Json) (path : String) (expected : List ResearchLab.WarningTest.Counts) :
    CommandElabM Unit := do
  unless expected.length == 4 do throwError "Expected four cells for {path}"
  let table ← field j path
  for key in ["00","01","10","11"], row in expected do
    check table key [row.1,row.2.1,row.2.2]

run_cmd do
  let r ← readStudy "roster"
  bindCells r "primary/counts/train" Agreement.history
  bindCells r "primary/counts/test" Agreement.later
  let s ← readStudy "sectors"
  let d ← readStudy "declines"
  bindCells d "primary/counts/train" ResourceWarnings.training
  bindCells d "primary/counts/test" ResourceWarnings.metals
  bindCells s "metals/primary/counts/train" ResourceWarnings.training
  bindCells s "metals/primary/counts/test" ResourceWarnings.metals
  bindCells s "fuels/primary/counts/test" ResourceWarnings.fuels
  bindCells s "ores/primary/counts/test" ResourceWarnings.ores

run_cmd do
  let x ← readStudy "outlook"
  let .ok book := (← field x "commodities").getObj? | throwError "Expected a commodity map"
  unless book.size == AnnualMass.materials.length do throwError "Commodity coverage changed"
  for t in AnnualMass.materials do
    let a ← field x ("commodities/" ++ t.name)
    check a "capacity" t.installed
    check a "capacity_leader" t.leading
    check a "output" t.production
    check a "outlook_2030" t.later
    check a "uncovered" (AnnualMass.exposed t)
    check a "uncovered_if_growth_plus_10_pct" (AnnualMass.favorable t)
  check x "commodities/Niobium/capacity_leader" AnnualMass.leading
  check x "commodities/Niobium/outside" AnnualMass.outside
  check x "niobium/apparent" AnnualMass.apparent
  check x "niobium/reported_subset" AnnualMass.narrow
  check x "niobium/at_95_pct" 152525
  check x "niobium/spare_at_full" 360500
  let y ← readStudy "reserve"
  check y "2025/lower" AnnualMass.gross
  check y "2025/kg_nb_lower" (toString AnnualMass.nonUS)
  let trade ← readStudy "imports"
  check trade "mirror/2025/us" "13643470.0"
  check trade "mirror/2025/be" "3639869.22"
  check trade "balance/gross_kg" "4561529.54"
  check (← readStudy "euro") "comparison/2025/annual" "3762989.00"

example : MirrorMass.us = 13643470 ∧ 100 * MirrorMass.exportBE = 363986922 ∧
    100 * MirrorMass.inbound = 456152954 ∧ MirrorMass.comext = 3762989 := by decide +kernel

run_cmd do
  let p ← readStudy "programs"
  check p "orders/issued_lb" OrderBook.orders
  check p "orders/total_lb" OrderBook.orders.sum
  check p "orders/accepted_lb_by_order" [OrderBook.accepted,0,0,0]
  check p "orders/if_only_total_acceptance_and_due_equals_first_lb" [39312,OrderBook.first]
  check p "orders/remaining_lb" 2754403
  check p "rounds/total" [912,OrderBook.later]
  check p "rounds/recertified" [350,OrderBook.recert]
  check p "rounds/new" [562,718]
  check p "project/recovered_klb" [115300,106500]
  check p "project/payable_klb" [78400,90500]

example : OrderBook.oldQty = 115300 ∧ OrderBook.newQty = 106500 ∧
    OrderBook.oldCredit = 78400 ∧ OrderBook.newCredit = 90500 := by decide +kernel

run_cmd do
  for (file,row) in [("renewal",Vehicles.recent),("renewal-earlier",Vehicles.older)] do
    let data ← readStudy file
    let parent ← field data "parent_lookup"
    check parent "arrangements" row.parents
    check parent "single_offer_parents" row.one
    check parent "multi_offer_parents" row.several
    check parent "orders" row.orders
    check parent "one" row.weightOne
    check parent "several" row.weightSeveral
    check data "weights/need_ids" (Vehicles.needs row).1
    check data "weights/need_orders" (Vehicles.needs row).2
    unless (← num parent "present") == row.weightOne + row.weightSeveral do
      throwError "Matched parent without offer data"
  let z ← field (← readStudy "renewal") "weights"
  check z "possible_by_weight" 17
  check z "upper_at_crossing" [242602,249279]
  check z "necessary_by_weight" 1480
  check z "lower_at_crossing" [242944,246230]

run_cmd do
  let c ← readStudy "coding"
  check c "late/primary/issues" [348,425]
  check c "late/influence/after" [["61300","65001"],["72174","75655"]]
  let z ← readStudy "science"
  check z "physical/tuning/step_saved" "13/20"
  check z "physical/tuning/crowded/max_service" "21/20"
  check z "physical/species/automatic" "993/1000"
  check z "physical/species/same_weight/max_service" "15625/3617"
  check z "physical/counting/automatic" "6891/8000"
  check z "physical/counting/same_weight/max_service" "500000/167341"
  check z "trial/sample" [53043,52872]
  check z "trial/limits/reads/uses" [61248,109692]
  check z "trial/limits/meetings/uses" [2023,1958]
  check z "trial/limits/recalls/uses" [1110,1027]
  check z "trial/limits/reads/whole" 94997
  check z "trial/limits/meetings/whole" 51338
  check z "trial/limits/recalls/whole" 49076
  check z "hosting/slots" [200,380,800,4000]
  check z "hosting/bill_microdollars" [44000,100000]
  check z "hosting/hourly_cents" [200,50]
  check z "hosting/vs_fp16" (80 : Float)
  check z "hosting/aggregate_tok_s_at_10" [2000,40000]

run_cmd do
  let rows ← readStudy "recycling"
  for (yr,k) in [("2023",false),("2024",true)] do
    let m ← num rows ("program/" ++ yr ++ "/produced")
    let r ← num rows ("program/" ++ yr ++ "/pct")
    unless (↑m : Rat) == ShareAudit.kg k && (↑r : Rat) == ShareAudit.pct k do
      throwError "Check the DLA germanium examples for {yr}"
  check rows "program/2025/delivered_to_date" 4396
  check rows "arithmetic/least_error_pp" "2330/1099"
  check rows "arithmetic/optimal_denominator" "219800/9"
  logInfo "Checked 13 continuity result files against nine study modules"
