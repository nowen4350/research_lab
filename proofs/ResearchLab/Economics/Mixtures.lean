import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic

namespace ResearchLab.Economics
open Finset

/-- An affine upper bound on each alternative remains valid for any common
mixture of the alternatives. Both measured quantities must use the same weights. -/
theorem mixture_bound {ι : Type*} (s : Finset ι) (w x y : ι → ℝ) (a b c : ℝ)
    (nonneg : ∀ i ∈ s, 0 ≤ w i) (total : ∑ i ∈ s, w i = 1)
    (pointwise : ∀ i ∈ s, a * x i + b * y i ≤ c) :
    a * (∑ i ∈ s, w i * x i) + b * (∑ i ∈ s, w i * y i) ≤ c := by
  have h : ∑ i ∈ s, w i * (a * x i + b * y i) ≤ ∑ i ∈ s, w i * c :=
    sum_le_sum fun i hi => mul_le_mul_of_nonneg_left (pointwise i hi) (nonneg i hi)
  rw [← sum_mul, total, one_mul] at h
  rw [mul_sum, mul_sum, ← sum_add_distrib]
  simpa only [mul_add, mul_left_comm (w _) a, mul_left_comm (w _) b] using h

end ResearchLab.Economics
