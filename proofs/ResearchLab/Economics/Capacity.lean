import Mathlib.Data.Real.Basic

namespace ResearchLab.Economics

/-- Sales at one positive price exceed the baseline precisely when both demand
and available capacity support that much revenue. -/
theorem spending_rebound (price demand capacity baseline : ℝ) (hp : 0 < price) :
    baseline < price * min demand capacity ↔
      baseline < price * demand ∧ baseline < price * capacity := by
  rcases le_total demand capacity with h | h
  · rw [min_eq_left h]
    exact ⟨fun b => ⟨b, lt_of_lt_of_le b (mul_le_mul_of_nonneg_left h hp.le)⟩, And.left⟩
  · rw [min_eq_right h]
    exact ⟨fun b => ⟨lt_of_lt_of_le b (mul_le_mul_of_nonneg_left h hp.le), b⟩, And.right⟩

end ResearchLab.Economics
