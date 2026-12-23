import Lean
import ResearchLab
import Studies

/- The driver imports the standalone studies too. Export constants used by the
   elaborated type and body, including references through generated helpers. -/
open Lean Elab Command

run_cmd do
  let env ← getEnv
  let some names ← IO.getEnv "LAB_MODULES" | throwError "Missing LAB_MODULES"
  let modules := (names.splitOn " ").map String.toName
  let allowed := [``propext, ``Classical.choice, ``Quot.sound]
  for mod in modules do
    let some idx := env.getModuleIdx? mod | throwError "Missing module {mod}"
    for decl in env.header.moduleData[idx.toNat]!.constants do
      -- Audit.lean covers the shared libraries. Check the standalone studies here too.
      unless (`ResearchLab).isPrefixOf mod || (`Studies).isPrefixOf mod do
        let extra := (← collectAxioms decl.name).filter fun ax => !allowed.contains ax
        unless extra.isEmpty do throwError "Unexpected axioms in {decl.name}: {extra}"
      let pos ← findDeclarationRanges? decl.name
      let line := (pos.map (·.selectionRange.pos.line)).getD 0
      let mut refs : Array String := #[]
      for name in decl.getUsedConstantsAsSet do
        let some dep := env.getModuleIdxFor? name | continue
        let owner := env.header.moduleNames[dep.toNat]!
        if owner ∈ modules then
          refs := refs.push name.toString
        else if (`Econlib).isPrefixOf owner || (`EconCSLib).isPrefixOf owner then
          refs := refs.push s!"{owner}:{name}"
      let row := Json.arr #[toJson mod.toString, toJson decl.name.toString, toJson line, toJson refs]
      IO.println ("LAB " ++ row.compress)
