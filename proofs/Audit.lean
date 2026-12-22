import Lean.Elab.Command
import Lean.Util.CollectAxioms
import ResearchLab
import Studies

open Lean Elab Command

-- Audit compiled declarations by source module, including private helpers.
-- Missing imports must fail even when the new file has never been built.
run_cmd do
  let env ← getEnv
  let allowed := [``propext, ``Classical.choice, ``Quot.sound]
  for root in ["ResearchLab", "Studies"] do
    let some entry := env.getModuleIdx? root.toName
      | throwError "Missing library root {root}"
    let imports := env.header.moduleData[entry.toNat]!.imports
    let files ← System.FilePath.walkDir root
    let mut total : Nat := 0
    for file in files.push (System.FilePath.mk (root ++ ".lean")) do
      unless file.extension == some "lean" do continue
      let mod := ((file.withExtension "").toString.replace "/" ".").toName
      if mod != root.toName && !imports.any (fun dep => dep.module == mod) then
        throwError "Register {mod} in {root}.lean"
      let some idx := env.getModuleIdx? mod
        | throwError "Not imported by the audit: {mod}"
      let data := env.header.moduleData[idx.toNat]!
      for dep in data.imports do
        if root == "ResearchLab" && (`Studies).isPrefixOf dep.module then
          throwError "Shared module {mod} imports study {dep.module}"
        if root == "Studies" && mod != `Studies && (`Studies).isPrefixOf dep.module then
          throwError "Study {mod} imports another study: {dep.module}"
      for decl in data.constants do
        let extra := (← collectAxioms decl.name).filter fun ax => !allowed.contains ax
        unless extra.isEmpty do throwError "Unexpected axioms in {decl.name}: {extra}"
        if decl.isTheorem && !decl.name.isInternal then
          total := total + 1
          logInfo m!"{mod} · {decl.name}"
    if total == 0 then throwError "No theorems found for {root}"
    logInfo m!"{root} checked {total} theorems"
