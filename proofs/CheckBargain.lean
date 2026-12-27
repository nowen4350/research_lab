import Lean
import Studies.ThreatRanking
import Studies.LicenseDemand
import Studies.CrisisWindow

open Lean Elab Command

private def compareRows (file : String) (rows : List (String × List Nat))
    (count : Nat) : CommandElabM Unit := do
  let path := "../research/material-pressure/" ++ file ++ ".json"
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


run_cmd do
  compareRows "coercion" Studies.ThreatRanking.comparison 9
  compareRows "license_demand" Studies.LicenseDemand.comparison 3
  compareRows "shifting" Studies.CrisisWindow.comparison 5

#check ResearchLab.Sorting.identity
#check ResearchLab.Sorting.flat
#check ResearchLab.Sorting.reversed
#check ResearchLab.Sorting.lower
#check ResearchLab.Sorting.shrink
#check Studies.ThreatRanking.same
#check Studies.ThreatRanking.adverse
#check Studies.ThreatRanking.from_US
#check Studies.ThreatRanking.trade_range
#check Studies.ThreatRanking.partial_gain
#check ResearchLab.PriorOrders.feasible
#check ResearchLab.PriorOrders.nonneg
#check ResearchLab.PriorOrders.peak
#check ResearchLab.PriorOrders.firm
#check ResearchLab.PriorOrders.interpolate
#check ResearchLab.PriorOrders.common
#check ResearchLab.PriorOrders.common_mono
#check Studies.LicenseDemand.early
#check Studies.LicenseDemand.service
#check Studies.LicenseDemand.promise
#check Studies.LicenseDemand.expected
#check Studies.LicenseDemand.attained
#check ResearchLab.AccessDeal.interval
#check ResearchLab.AccessDeal.participation
#check ResearchLab.AccessDeal.shift
#check ResearchLab.AccessDeal.maximum
#check ResearchLab.AccessDeal.prefer
#check Studies.CrisisWindow.quota
#check Studies.CrisisWindow.trigger
#check Studies.CrisisWindow.minimum
#check Studies.CrisisWindow.opening
#check Studies.CrisisWindow.joint_window
#check Studies.CrisisWindow.seller_window
#check Studies.CrisisWindow.thresholds
#check Studies.CrisisWindow.quiet
