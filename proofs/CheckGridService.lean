import Lean
import Studies.EasternPower
import Studies.HourlyService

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


run_cmd do
  compareRows "power" Studies.EasternPower.comparison 7
  compareRows "window" Studies.HourlyService.comparison 6

#check ResearchLab.PeakWindow.net_service
#check ResearchLab.PeakWindow.contract_iff
#check ResearchLab.PeakWindow.optimal
#check ResearchLab.PeakWindow.mean_attained
#check ResearchLab.PeakWindow.prefix_iff
#check ResearchLab.PeakWindow.interval
#check ResearchLab.PeakWindow.blend
#check ResearchLab.Coincident.floor
#check ResearchLab.Coincident.ceiling
#check ResearchLab.Coincident.per_site
#check ResearchLab.Coincident.capital
#check ResearchLab.Coincident.equal
#check ResearchLab.Coincident.optimal
#check Studies.EasternPower.inconsistency
#check Studies.EasternPower.guarantee
#check Studies.EasternPower.budget
#check Studies.EasternPower.small_site
#check Studies.EasternPower.all_slack
#check Studies.EasternPower.choices
#check Studies.HourlyService.july
#check Studies.HourlyService.extra
#check Studies.HourlyService.urgent
#check Studies.HourlyService.no_buffer
#check Studies.HourlyService.energy
#check Studies.HourlyService.transfer
#check Studies.HourlyService.repair
#check Studies.HourlyService.price
