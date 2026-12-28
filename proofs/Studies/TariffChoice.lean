import ResearchLab.Economics.InverseChoice
import Mathlib.Tactic.NormNum

/-! Welfare changes in units of 0.001 percent. The no-change outcome is zero. -/
namespace Studies.TariffChoice

/-- Neither the no-reply nor full-reply branch beats the baseline.
Uncertainty between these two branches cannot rescue a move. -/
theorem reply_mix (a b p : ℝ) (ha : a < 0) (hb : b < 0)
    (hp : 0 ≤ p) (hu : p ≤ 1) : (1 - p) * a + p * b < 0 := by
  have h := mul_nonneg (sub_nonneg.mpr hu) (sub_nonneg.mpr (le_max_left a b))
  have k := mul_nonneg hp (sub_nonneg.mpr (le_max_right a b))
  linarith [max_lt ha hb]

/-- Printed welfare pairs (u,c) and (s,r), true pairs (x,y) and (a,b).
Only the four adverse sides of the half-unit rounding boxes are needed.
The second pair must be attainable, including the foreign response. -/
theorem printed (u c s r x y a b w : ℝ) (hw : 0 ≤ w)
    (hx : x ≤ u + 1/2) (hy : c - 1/2 ≤ y)
    (ha : s - 1/2 ≤ a) (hb : b ≤ r + 1/2)
    (home : 20 * u + 11 < 2 * s) (away : 2 * r + 11 ≤ 20 * c) :
    x - w * y < 0 ∨ x - w * y < a - w * b := by
  apply ResearchLab.InverseChoice.two_axes _ _ _ _ (1/10) w (by norm_num) (by norm_num) hw
  · linarith
  · linarith

end Studies.TariffChoice
