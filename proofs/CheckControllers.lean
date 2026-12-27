import Lean
import Studies.RobotDeadline
import Studies.ExecutionScale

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
  compareRows "rondo" Studies.RobotDeadline.comparison 11
  compareRows "execution" Studies.ExecutionScale.comparison 8

#check ResearchLab.ServiceMix.lead
#check ResearchLab.ServiceMix.reverse
#check ResearchLab.ServiceMix.window
#check ResearchLab.ServiceMix.critical
#check ResearchLab.ServiceMix.gain
#check ResearchLab.ServiceMix.incremental
#check ResearchLab.ServiceMix.expands
#check ResearchLab.ServiceMix.separated
#check ResearchLab.ServiceMix.failure
#check ResearchLab.ServiceMix.bundles
#check ResearchLab.JointService.ordered
#check ResearchLab.JointService.band
#check ResearchLab.JointService.order
#check ResearchLab.JointService.sharp
#check ResearchLab.JointService.robust
#check ResearchLab.JointService.guarantee
#check ResearchLab.JointService.blur
#check ResearchLab.JointService.scale
#check Studies.RobotDeadline.chosen
#check Studies.RobotDeadline.certified
#check Studies.RobotDeadline.decision
#check Studies.RobotDeadline.weighting
#check Studies.RobotDeadline.accepted
#check Studies.ExecutionScale.three
#check Studies.ExecutionScale.additions
#check Studies.ExecutionScale.high_local
#check Studies.ExecutionScale.cross
#check Studies.ExecutionScale.sizes
#check Studies.ExecutionScale.chips
#check Studies.ExecutionScale.counts
#check Studies.ExecutionScale.overturn
