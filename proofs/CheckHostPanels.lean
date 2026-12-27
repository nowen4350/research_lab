import Lean
import Studies.ServiceList
import Studies.QuotaOffers
import Studies.RouteLoads
import Studies.TradeScale
import Studies.RevenuePact
import Studies.ScopeSignals

open Lean Elab Command

private def compareRows (file : String) (rows : List (String × List Nat))
    (count : Nat) : CommandElabM Unit := do
  let path := "../research/capital-worlds/" ++ file ++ ".json"
  let .ok data := Json.parse (← IO.FS.readFile path)
    | throwError "Missing or invalid results for {file}"
  let .ok records := data.getObjVal? "certificates" | throwError "Missing certificate rows"
  let .ok fields := records.getObj? | throwError "Expected comparison names"
  unless fields.size = rows.length ∧ fields.size = count do
    throwError "Check number of comparisons for {file}"
  for (name, expected) in rows do
    let .ok actual := records.getObjValAs? (List Nat) name
      | throwError "Missing or invalid comparison {name}"
    unless actual == expected do throwError "Recheck quantities for {file}, {name}"
  logInfo m!"Matched {count} comparisons in {file}"


private def table (file : String) : CommandElabM Json := do
  let .ok content := Json.parse (← IO.FS.readFile ("../research/capital-worlds/" ++ file ++ ".json"))
    | throwError "Missing or invalid file {file}"
  return content

open Studies.ServiceList

run_cmd do
  let graph ← table "host-graph"
  unless (graph.getObjVal? "regions").toOption == some (toJson areas) do
    throwError "Check provider headquarters"
  let .ok lines := graph.getObjVal? "classes" >>= Json.getArr?
    | throwError "Missing incidence table"
  let mut c := #[]
  let mut u := #[]
  for row in lines do
    let .ok g := row.getArrVal? 0 >>= Json.getStr? | throwError "Invalid market"
    let .ok xs := row.getArrVal? 1 >>= fromJson? (α := List Nat) | throwError "Invalid menu"
    let .ok n := row.getArrVal? 2 >>= Json.getNat? | throwError "Invalid weight"
    unless n > 0 && n ≤ 89 do throwError "Unexpected weight"
    if g == "C" then c := c ++ Array.replicate n xs
    else if g == "U" then u := u ++ Array.replicate n xs
    else throwError "Unrecognized area"
  unless c.toList == menusC && u.toList == menusU do throwError "Incidence changed"
  let .ok plans := (← table "host-slots").getObjVal? "witnesses" | throwError "Missing plans"
  for (name, plan, cut) in schedules do
    let .ok row := plans.getObjVal? name | throwError "Missing {name}"
    unless (row.getObjVal? "plan").toOption == some (toJson plan) &&
           (row.getObjVal? "cut").toOption == some (toJson cut) do
      throwError "Different witness for {name}"
  unless ((← table "priority").getObjVal? "base").toOption == some (toJson basePlan) do
    throwError "Different independent schedule"
  logInfo m!"Matched {c.size + u.size} menus, {areas.length} regions and {schedules.length} witnesses"
  compareRows "host-slots" Studies.ServiceList.comparison 8
  compareRows "priority" Studies.QuotaOffers.comparison 7
  compareRows "host-load" Studies.RouteLoads.comparison 10
  compareRows "host-capacity" Studies.RouteLoads.ceilings 4
  compareRows "service-trade" Studies.TradeScale.comparison 6
  compareRows "scope-signals" Studies.ScopeSignals.comparison 6

#check ResearchLab.ServiceMenus.book
#check ResearchLab.ServiceMenus.split
#check ResearchLab.ServiceMenus.add_vendor
#check ResearchLab.ServiceMenus.charge
#check ResearchLab.ServiceMenus.upper
#check ResearchLab.ServiceMenus.certified
#check Studies.ServiceList.cFirst_best
#check Studies.ServiceList.uFirst_best
#check Studies.ServiceList.onlyC_best
#check Studies.ServiceList.onlyU_best
#check Studies.ServiceList.tight_best
#check Studies.ServiceList.full_best
#check Studies.ServiceList.withoutCS_best
#check Studies.ServiceList.withoutUS_best
#check Studies.ServiceList.rivalry
#check Studies.ServiceList.requires_seventeen
#check Studies.ServiceList.separate
#check Studies.ServiceList.remaining
#check ResearchLab.QuotaContest.gap
#check ResearchLab.QuotaContest.best
#check ResearchLab.QuotaContest.cost
#check ResearchLab.QuotaContest.lottery
#check ResearchLab.QuotaContest.swap
#check ResearchLab.QuotaContest.ordered
#check ResearchLab.QuotaContest.any_order
#check ResearchLab.QuotaContest.one
#check Studies.QuotaOffers.disputed
#check Studies.QuotaOffers.equal
#check Studies.QuotaOffers.odds
#check Studies.QuotaOffers.payment
#check Studies.RouteLoads.cut
#check Studies.RouteLoads.first
#check Studies.RouteLoads.minimum
#check Studies.RouteLoads.faster
#check Studies.RouteLoads.adjacent
#check Studies.RouteLoads.flexible
#check Studies.RouteLoads.directed
#check ResearchLab.RealTerms.support
#check ResearchLab.RealTerms.budget
#check ResearchLab.RealTerms.demand
#check ResearchLab.RealTerms.optimal
#check ResearchLab.RealTerms.clearing
#check ResearchLab.RealTerms.change
#check ResearchLab.RealTerms.gains
#check ResearchLab.RealTerms.loss
#check ResearchLab.RealTerms.peak
#check ResearchLab.RealTerms.expanding
#check ResearchLab.NationalSupply.units
#check ResearchLab.NationalSupply.difference
#check ResearchLab.NationalSupply.earlier
#check ResearchLab.NationalSupply.later
#check ResearchLab.NationalSupply.choice
#check ResearchLab.NationalSupply.home
#check ResearchLab.NationalSupply.reciprocal
#check ResearchLab.DividedSupply.receipts
#check ResearchLab.DividedSupply.difference
#check ResearchLab.DividedSupply.sufficient
#check ResearchLab.DividedSupply.scaled
#check ResearchLab.DividedSupply.upper
#check ResearchLab.DividedSupply.stable
#check ResearchLab.DividedSupply.curtail
#check Studies.TradeScale.first
#check Studies.TradeScale.twoMargins
#check Studies.TradeScale.split
#check Studies.TradeScale.compute
#check Studies.TradeScale.machine
#check Studies.RevenuePact.values
#check Studies.RevenuePact.interval
#check Studies.RevenuePact.interior
#check Studies.RevenuePact.binding
#check Studies.RevenuePact.enough
#check Studies.RevenuePact.slope
#check Studies.RevenuePact.necessary
#check Studies.RevenuePact.minimum
#check Studies.RevenuePact.conditional
#check Studies.RevenuePact.saving
#check Studies.ScopeSignals.sharp
#check Studies.ScopeSignals.bounds
#check Studies.ScopeSignals.probability
#check Studies.ScopeSignals.recover
#check Studies.ScopeSignals.interaction
#check Studies.ScopeSignals.sensitivity
#check Studies.ScopeSignals.rounded
