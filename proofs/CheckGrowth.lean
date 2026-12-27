import Lean
import Studies.Delivery
import Studies.GrowthCases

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
  compareRows "reproduction" Studies.GrowthCases.comparison 9

#check ResearchLab.Reproduction.total
#check ResearchLab.Reproduction.menu
#check ResearchLab.Reproduction.period
#check ResearchLab.Reproduction.budget
#check ResearchLab.Reproduction.sharp
#check ResearchLab.Reproduction.free
#check ResearchLab.Reproduction.linear
#check ResearchLab.Reproduction.finite
#check ResearchLab.Reproduction.dual
#check ResearchLab.Reproduction.kit
#check ResearchLab.GrowthTrade.bound
#check ResearchLab.GrowthTrade.possible_weights
#check ResearchLab.GrowthTrade.formula
#check ResearchLab.GrowthTrade.scale_value
#check ResearchLab.GrowthTrade.local_path
#check ResearchLab.GrowthTrade.specialized
#check ResearchLab.GrowthTrade.optimal
#check ResearchLab.GrowthTrade.composition
#check ResearchLab.GrowthTrade.trade_gain
#check ResearchLab.GrowthTrade.horizon
#check ResearchLab.GrowthTrade.binding
#check ResearchLab.Saving.interior
#check ResearchLab.Saving.no_new
#check ResearchLab.Saving.log_line
#check ResearchLab.Saving.unit_bound
#check ResearchLab.Saving.optimal
#check ResearchLab.Saving.attained
#check ResearchLab.Recurring.early
#check ResearchLab.Recurring.zero
#check ResearchLab.Recurring.positive
#check ResearchLab.Recurring.at_most
#check ResearchLab.Recurring.cheap_first
#check ResearchLab.Recurring.long_first
#check ResearchLab.Recurring.geometric
#check ResearchLab.Recurring.unconstrained
#check ResearchLab.Assurance.account
#check ResearchLab.Assurance.cover
#check ResearchLab.Assurance.first_iff
#check ResearchLab.Assurance.frozen
#check ResearchLab.Assurance.buffer
#check ResearchLab.Assurance.rebuildable
#check ResearchLab.Assurance.sized
#check ResearchLab.Assurance.launch
#check Studies.Delivery.outward
#check Studies.Delivery.gate
#check Studies.Delivery.threshold
#check Studies.Delivery.factory
#check Studies.Delivery.compute
#check Studies.Delivery.opening
#check Studies.GrowthCases.copies
#check Studies.GrowthCases.services
#check Studies.GrowthCases.inverse
#check Studies.GrowthCases.direction
#check Studies.GrowthCases.condition
#check Studies.GrowthCases.reversal
#check Studies.GrowthCases.distribution
#check Studies.GrowthCases.crossing
