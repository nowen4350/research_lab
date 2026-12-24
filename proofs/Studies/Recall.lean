import ResearchLab.Economics.Qualification
import Mathlib.Data.Fintype.Powerset
import Mathlib.Tactic.NormNum

namespace Studies.Recall
open ResearchLab.Qualification

/-- Three physical units, two jobs. Each job has two options. Unit 2 can
be counted in inventory without being qualified for either job. -/
def qualified (third : Bool) (j : Bool) : Finset (Fin 3) :=
  if j && third then {1, 2} else {0, 1}

/-- Two suppliers per buyer is insufficient information, even with a known
inventory and even if replanning after any single loss is allowed. -/
theorem same_counts :
    (∀ b j, (qualified b j).card = 2) ∧
    Survives (qualified true) ∅ 1 ∧ ¬ Survives (qualified false) ∅ 1 := by
  rw [survives_iff, survives_iff]
  decide

/-- Both lines can be lost together. The geographic or corporate grouping
matters even if a single unit loss is always survivable. -/
theorem common_failure : ¬ Survives (qualified true) {0, 2} 0 := by
  rw [survives_iff]
  decide

/-- A revision below a parent changes it once if it entered that total
once. The equality neither identifies distinct vehicles nor deduplicates
other branches. -/
theorem revise_once (others before after removed : ℕ) (h : before = after + removed) :
    others + before - removed = others + after := by omega

/-- Conditional on Denso's sum and the dated Honda correction. All amounts
are campaign entries. No assumption about the physical component count. -/
theorem six_campaigns (others : ℕ) (source : others + 628124 = 2483801) :
    others + 624552 = 2480229 := by
  have h := revise_once others 628124 624552 3572 (by decide)
  omega

/-- Report numbers are relative to each campaign. Synchronized and first
reports give opposite comparisons. Units count reported remedies. -/
theorem ranking_switch :
    49907 * 624552 > 245025 * 121038 ∧
    49907 * 624552 < 540439 * 121038 := by decide

end Studies.Recall
