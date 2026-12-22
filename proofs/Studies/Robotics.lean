import ResearchLab.Economics.Stocks
import Mathlib.Tactic.NormNum

namespace Studies.Robotics

/-- Kilograms of finished magnets and recoverable magnet material, in consistent
equivalent units. With zero opening stock and a hypothetical two kg per robot,
fourteen years at 140 million kg of outside input per year cannot supply a billion. -/
theorem magnet_floor (stock inflow loss : ℕ → ℝ)
    (step : ∀ t < 14, inflow t - loss t = stock (t + 1) - stock t)
    (start : stock 0 = 0) (lost : ∀ t < 14, 0 ≤ loss t)
    (supply : ∀ t < 14, inflow t ≤ 140000000) :
    stock 14 < 1000000000 * 2 := by
  have h := ResearchLab.Economics.stock_ceiling stock inflow loss 14 140000000 step lost supply
  rw [start, sub_zero] at h
  exact lt_of_le_of_lt h (by norm_num [nsmul_eq_mul])

end Studies.Robotics
