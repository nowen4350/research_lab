import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! Excluding a choice without selecting a preference weight. -/
namespace ResearchLab.InverseChoice

/-- A weighted comparison is only a witness. The agent needs access to the
two original alternatives, never to a lottery over them. -/
theorem better_alternative (x a b t : ℝ) (ht : 0 ≤ t) (hu : t ≤ 1)
    (h : x < (1 - t) * a + t * b) : x < a ∨ x < b := by
  by_contra bad
  have ha : a ≤ x := le_of_not_gt (fun e => bad (.inl e))
  have hb : b ≤ x := le_of_not_gt (fun e => bad (.inr e))
  linarith [mul_le_mul_of_nonneg_left ha (sub_nonneg.mpr hu),
    mul_le_mul_of_nonneg_left hb ht]

/-- Changes from a common reference. A witness on both coordinates works
for all nonnegative weights on reducing the other party's score. -/
theorem two_axes (x y a b t w : ℝ) (ht : 0 ≤ t) (hu : t ≤ 1) (hw : 0 ≤ w)
    (hx : x < t * a) (hy : t * b ≤ y) :
    x - w * y < 0 ∨ x - w * y < a - w * b := by
  apply better_alternative _ _ _ t ht hu
  linarith [mul_le_mul_of_nonneg_left hy hw]

end ResearchLab.InverseChoice
