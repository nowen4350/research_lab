import ResearchLab.Economics.Capacity
import Mathlib.Tactic.NormNum

namespace Studies.Production

/-- At 50 per order and demand of 400, spending rebounds above 10000
exactly when the review team can clear more than 200 orders. -/
theorem review_threshold (capacity : ℝ) :
    10000 < 50 * min 400 capacity ↔ 200 < capacity := by
  rw [ResearchLab.Economics.spending_rebound _ _ _ _ (by norm_num),
    and_iff_right (show (10000 : ℝ) < 50 * 400 by norm_num)]
  conv_lhs => lhs; rw [show (10000 : ℝ) = 50 * 200 by norm_num]
  exact mul_lt_mul_iff_right₀ (by norm_num : (0 : ℝ) < 50)

end Studies.Production
