import Lean
import Studies.SupplyReview

open Lean Elab Command

/-! Guard the two quantities and their origin split in the numerical
application. The paired Census reconciliation is a separate Python replay. -/
run_cmd do
  let raw ← IO.FS.readFile "../research/supply-review/results.json"
  let .ok j := Json.parse raw | throwError "Invalid supply results"
  let .ok trade := j.getObjVal? "trade" | throwError "Missing trade comparison"
  let .ok forms := trade.getObjVal? "covered_forms" | throwError "Missing matched forms"
  for (code, total, top) in [("7202934000", 1386224, 1386224),
                               ("7202938000", 9606624, 6958469)] do
    let .ok cell := forms.getObjVal? code | throwError "Missing ferroniobium line {code}"
    for (key, expected) in [("later", Json.num total), ("top_amount", Json.num top),
                            ("unit", Json.str "KG"), ("leader", Json.str "BRAZIL")] do
      let .ok found := cell.getObjVal? key | throwError "Missing {code} field {key}"
      unless found == expected do throwError "Recheck {code} field {key}"
  let .ok year := j.getObjVal? "2026" | throwError "Missing procurement year"
  let .ok g := year.getObjVal? "grade_check" | throwError "Missing grade check"
  let .ok pounds := g.getObjVal? "five_year_estimate_lb" | throwError "Missing pounds"
  unless pounds == Json.str "1288081.96" do throwError "Recheck solicitation mass"
  let .ok ppm := g.getObjVal? "three_maxima_ppm" | throwError "Missing chemistry"
  for (key, expected) in [("phosphorus", 200), ("sulfur", 200), ("silicon", 4000)] do
    let .ok field := ppm.getObjVal? key | throwError "Missing {key}"
    unless field == Json.num expected do throwError "Recheck {key} in parts per million"
  let .ok mass := j.getObjVal? "manganese_ppm" | throwError "Missing manganese illustration"
  for (key, expected) in [("C",400), ("S",500), ("P",50), ("Fe_Si_Se",2050),
                          ("oxygen_no_discount",4000), ("calculated",997000),
                          ("minimum_mass",990000), ("flake_line",995000)] do
    let .ok field := mass.getObjVal? key | throwError "Missing {key}"
    unless field == Json.num expected do throwError "Recheck manganese {key}"
  logInfo "Checked both ferroniobium lines, solicitation mass and both sets of assay limits"
