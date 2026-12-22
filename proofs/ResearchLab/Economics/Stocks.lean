import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic

namespace ResearchLab.Economics

open Finset

/-- A system boundary counts every unit at most once. Internal transfers cancel. -/
theorem stock_balance (stock inflow loss : ℕ → ℝ) (n : ℕ)
    (step : ∀ t < n, inflow t - loss t = stock (t + 1) - stock t) :
    ∑ t ∈ range n, inflow t = stock n - stock 0 + ∑ t ∈ range n, loss t := by
  rw [← sub_eq_iff_eq_add, ← sum_sub_distrib]
  exact (sum_congr rfl fun t ht => step t (mem_range.mp ht)).trans (sum_range_sub stock n)

/-- A uniform bound on outside input also bounds net additions over the horizon. -/
theorem stock_ceiling (stock inflow loss : ℕ → ℝ) (n : ℕ) (cap : ℝ)
    (step : ∀ t < n, inflow t - loss t = stock (t + 1) - stock t)
    (lost : ∀ t < n, 0 ≤ loss t) (supply : ∀ t < n, inflow t ≤ cap) :
    stock n - stock 0 ≤ n • cap := by
  have h : stock n - stock 0 ≤ ∑ t ∈ range n, inflow t := by
    rw [stock_balance stock inflow loss n step]
    exact le_add_of_nonneg_right (sum_nonneg fun i hi => lost i (mem_range.mp hi))
  have bound : ∑ t ∈ range n, inflow t ≤ ∑ _t ∈ range n, cap :=
    sum_le_sum fun i hi => supply i (mem_range.mp hi)
  simpa only [sum_const, card_range] using h.trans bound

/-- With no initial inventory, unlimited storage and a constant annual delivery,
every feed requirement can be met before that year's returns exactly when
all cumulative net requirements (including today's gross feed) fit the allowance. -/
theorem delivery_iff_prefix (bank feed recovered : ℕ → ℝ) (n : ℕ) (cap : ℝ)
    (start : bank 0 = 0)
    (step : ∀ t < n, cap - (feed t - recovered t) = bank (t + 1) - bank t) :
    (∀ t < n, feed t ≤ bank t + cap) ↔
    (∀ t < n, feed t + ∑ i ∈ range t, (feed i - recovered i) ≤ (t + 1) • cap) := by
  have identity (t : ℕ) (ht : t < n) :
      t • cap = bank t + ∑ i ∈ range t, (feed i - recovered i) := by
    simpa only [sum_const, card_range, start, sub_zero] using
      stock_balance bank (fun _ => cap) (fun i => feed i - recovered i) t
        (fun i hi => step i (lt_trans hi ht))
  apply forall_congr'
  intro t
  apply forall_congr'
  intro ht
  rw [succ_nsmul, identity t ht, add_right_comm (bank t), add_le_add_iff_right]

end ResearchLab.Economics
