import ResearchLab.Economics.Stocks
import Mathlib.Algebra.BigOperators.Ring.Finset

namespace ResearchLab.Economics
open Finset

/-- Flow during the last of n periods, zero for an empty history. Each period's
entrants follow the same age profile from age zero. -/
def cohortFlow (entry profile : ℕ → ℝ) (n : ℕ) : ℝ :=
  ∑ age ∈ range n, entry (n - 1 - age) * profile age

/-- New entrants add their initial flow and each earlier group ages one step. -/
theorem cohort_change (entry profile : ℕ → ℝ) (n : ℕ) :
    cohortFlow entry profile (n + 1) - cohortFlow entry profile n =
      (∑ a ∈ range n, entry (n - 1 - a) * (profile (a + 1) - profile a)) +
        entry n * profile 0 := by
  unfold cohortFlow
  rw [sum_range_succ', add_sub_right_comm, ← sum_sub_distrib]
  simp only [Nat.add_sub_cancel, Nat.sub_zero]
  congr 1
  apply sum_congr rfl
  intro a _
  rw [Nat.add_comm a 1, ← Nat.sub_sub, mul_sub, Nat.add_comm 1 a]

/-- Equal additions make the increase equal to the current flow of the oldest
group. This identity also permits falling utilization and retirements. -/
theorem constant_entry_change (size : ℝ) (profile : ℕ → ℝ) (n : ℕ) :
    cohortFlow (fun _ => size) profile (n + 1) - cohortFlow (fun _ => size) profile n =
      size * profile n := by
  unfold cohortFlow
  rw [sum_range_succ, add_sub_cancel_left]

/-- With a nonnegative, nondecreasing age profile, a floor on additions gives a
floor on growth. No particular functional form or saturation date is needed. -/
theorem cohort_growth_floor (entry profile : ℕ → ℝ) (n : ℕ) (floor : ℝ)
    (pace : ∀ c ≤ n, floor ≤ entry c)
    (initial : 0 ≤ profile 0) (ramp : ∀ a < n, profile a ≤ profile (a + 1)) :
    floor * profile n ≤ cohortFlow entry profile (n + 1) - cohortFlow entry profile n := by
  rw [cohort_change]
  calc
    floor * profile n =
        (∑ a ∈ range n, floor * (profile (a + 1) - profile a)) + floor * profile 0 := by
      rw [← mul_sum, sum_range_sub, mul_sub, sub_add_cancel]
    _ ≤ _ := by
      refine add_le_add (sum_le_sum ?_) (mul_le_mul_of_nonneg_right (pace n le_rfl) initial)
      intro a ha
      exact mul_le_mul_of_nonneg_right
        (pace _ ((Nat.sub_le _ _).trans (Nat.sub_le _ _)))
        (sub_nonneg.mpr (ramp a (mem_range.mp ha)))

end ResearchLab.Economics
