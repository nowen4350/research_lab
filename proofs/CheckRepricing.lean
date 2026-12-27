import Lean
import Studies.Repricing
import Studies.Staging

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
  compareRows "repricing" Studies.Repricing.comparison 5
  compareRows "investment" Studies.Repricing.accounts 6
  compareRows "reset" Studies.Staging.comparison 4

#check ResearchLab.InvestmentShare.recover
#check ResearchLab.InvestmentShare.increasing
#check ResearchLab.InvestmentShare.floor
#check ResearchLab.InvestmentShare.envelope
#check ResearchLab.InvestmentShare.threshold
#check ResearchLab.InvestmentShare.reversal
#check Studies.Repricing.reconciliation
#check Studies.Repricing.revaluation
#check Studies.Repricing.mix
#check Studies.Repricing.other
#check Studies.Repricing.nine
#check Studies.Repricing.eleven
#check ResearchLab.StagedCapital.saved
#check ResearchLab.StagedCapital.cap
#check ResearchLab.StagedCapital.early
#check ResearchLab.StagedCapital.shell
#check ResearchLab.StagedCapital.bargain
#check ResearchLab.StagedCapital.mean_gap
#check Studies.Staging.amounts
#check Studies.Staging.policies
#check Studies.Staging.minimum
#check Studies.Staging.seller
#check Studies.Staging.midpoint
