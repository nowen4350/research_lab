import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Data.Real.Basic

namespace Studies.DataCenters

open Finset

/-- One GPU type. Each day has its own nonnegative rental price per GPU-hour.
    The same daily limit on billable GPU-hours applies throughout the window.
    Allow any sales up to that limit. Can gross receipts reach a given target? -/
theorem spot_revenue_iff (days : Finset ℕ) (price : ℕ → ℝ) (limit target : ℝ)
    (hp : ∀ d ∈ days, 0 ≤ price d) (hl : 0 ≤ limit) :
    (∃ paid : ℕ → ℝ, (∀ d ∈ days, 0 ≤ paid d ∧ paid d ≤ limit) ∧
      target ≤ ∑ d ∈ days, price d * paid d) ↔
    target ≤ (∑ d ∈ days, price d) * limit := by
  rw [Finset.sum_mul]
  constructor
  · rintro ⟨paid, feasible, gross⟩
    exact gross.trans (sum_le_sum fun d hd =>
      mul_le_mul_of_nonneg_left (feasible d hd).2 (hp d hd))
  · exact fun gross => ⟨fun _ => limit, fun _ _ => ⟨hl, le_rfl⟩, gross⟩

end Studies.DataCenters
