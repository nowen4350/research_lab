import Lean
import Studies.TariffLearning

/-! Match all six costs and six listing probabilities to the public
bargaining file, including the shared benefit contrast against delay. -/
open Lean Elab Command Studies.TariffLearning

private def field (j : Json) (k : String) : CommandElabM Json := do
  let .ok v := j.getObjVal? k | throwError "Missing field {k}"
  pure v

private def fraction (j : Json) (k : String) : CommandElabM ℚ := do
  let .ok v := (← field j k).getNum? | throwError "Expected a decimal at {k}"
  pure ((v.mantissa : ℚ) / 10 ^ v.exponent)

private def verify (j : Json) (key : String) (s : Rule) : CommandElabM Unit := do
  let .ok rows := (← field j key).getArr? | throwError "Expected decisions"
  let [a, d, f] := rows.toList | throwError "Need all three moves"
  unless (← fraction a "named") == (game.rival s).p &&
      (← fraction d "named") == game.waiting.p &&
      (← fraction f "named") == (game.signal s).p do
    throwError "Recheck the listing probabilities for {key}"
  let base ← fraction d "loss"
  unless base - (← fraction a "loss") - 3/1000 == game.alternative s &&
      base - (← fraction f "loss") + 3/1000 == game.gain s do
    throwError "Recheck the gains for {key}"

run_cmd do
  let data ← IO.FS.readFile "../research/capital-worlds/bargaining-results.json"
  let .ok j := Json.parse data | throwError "Invalid bargaining file"
  let rows ← field (← field j "policy") "responses"
  verify rows "responsive" .responsive
  verify rows "frozen" .frozen
  logInfo "Verified six response probabilities and gains from six costs."

#print axioms ResearchLab.Experiment.upper
#print axioms ResearchLab.Experiment.attain
#print axioms ResearchLab.Experiment.silent
#print axioms Studies.TariffLearning.compressed
#print axioms Studies.TariffLearning.redraw_loss
#print axioms Studies.TariffLearning.cutoff
#print axioms Studies.TariffLearning.no_gain
