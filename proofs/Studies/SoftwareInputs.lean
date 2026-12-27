import ResearchLab.Economics.InputShift
import Mathlib.Tactic.NormNum

/-! Published US 2017 benchmark coefficients at their printed precision.
Both outputs are in a common price convention. No assertion about physical watts. -/
namespace Studies.SoftwareInputs
open ResearchLab.InputShift

/-- IxI_TR electric power row, custom programming and hosting columns. -/
theorem power (added : ℝ) :
    0 < change (25855 / 10000000) (130739 / 10000000) 1 added ↔
      25855 / 130739 < added := by
  rw [increase_iff (by norm_num)]
  norm_num

/-- A hypothetical one-percent slice of the same positive domestic supply
values. This is not a statement about eligible outside buyers. -/
theorem programming {r : ℝ} (lo : 0 ≤ r) (hi : r ≤ 1) :
    allocation (116107 / 269868) (1 / 100) (1 / 100 * r) ∧
      1 / 100 * r / (1 / 100) = r :=
  any_share (by norm_num) (by norm_num) (by norm_num) lo hi

end Studies.SoftwareInputs
