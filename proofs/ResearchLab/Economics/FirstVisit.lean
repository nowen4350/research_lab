import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! Bounds on exposure to a source along a cost-weighted path.
Each column of weights allocates at most one unit. Unallocated mass terminates. -/

namespace ResearchLab.FirstVisit

open Finset

variable {I : Type*} (s : Finset I) (hit : I → Bool) (w : I → I → ℝ)

noncomputable def lower : ℕ → I → ℝ
  | 0, j => if hit j then 1 else 0
  | n+1, j => if hit j then 1 else ∑ i ∈ s, w i j * lower n i

noncomputable def remaining : ℕ → I → ℝ
  | 0, j => if hit j then 0 else 1
  | n+1, j => if hit j then 0 else ∑ i ∈ s, w i j * remaining n i

variable (positive : ∀ i ∈ s, ∀ j, 0 ≤ w i j)
variable (budget : ∀ j, (∑ i ∈ s, w i j) ≤ 1)

include positive in
theorem nonnegative (n : ℕ) (j : I) :
    0 ≤ lower s hit w n j ∧ 0 ≤ remaining s hit w n j := by
  induction n generalizing j with
  | zero => cases e : hit j <;> simp [lower, remaining, e]
  | succ n ih =>
    cases e : hit j
    · simp only [lower, remaining, e, Bool.false_eq_true, ↓reduceIte]
      exact ⟨sum_nonneg fun i hi => mul_nonneg (positive i hi j) (ih i).1,
        sum_nonneg fun i hi => mul_nonneg (positive i hi j) (ih i).2⟩
    · simp [lower, remaining, e]

include positive budget in
theorem mass (n : ℕ) (j : I) :
    lower s hit w n j + remaining s hit w n j ≤ 1 := by
  induction n generalizing j with
  | zero => cases e : hit j <;> simp [lower, remaining, e]
  | succ n ih =>
    cases e : hit j
    · simp only [lower, remaining, e, Bool.false_eq_true, ↓reduceIte, ← sum_add_distrib]
      refine le_trans (sum_le_sum ?_) (budget j)
      intro i hi
      simpa only [mul_add, mul_one] using mul_le_mul_of_nonneg_left (ih i) (positive i hi j)
    · simp [lower, remaining, e]

include positive budget in
/-- A finite upper bound on every future truncation, cycles included.
A path that never reaches the target may contribute to the remainder forever. -/
theorem extension (n k : ℕ) (j : I) :
    lower s hit w n j ≤ lower s hit w (n+k) j ∧
    lower s hit w (n+k) j ≤ lower s hit w n j + remaining s hit w n j := by
  induction n generalizing j with
  | zero =>
    rw [Nat.zero_add]
    cases e : hit j
    · have h := mass s hit w positive budget k j
      obtain ⟨l,r⟩ := nonnegative s hit w positive k j
      simp only [lower, remaining, e, Bool.false_eq_true, ↓reduceIte, zero_add]
      exact ⟨l, (le_add_of_nonneg_right r).trans h⟩
    · cases k <;> simp [lower, remaining, e]
  | succ n ih =>
    rw [Nat.succ_add]
    cases e : hit j
    · simp only [lower, remaining, e, Bool.false_eq_true, ↓reduceIte, ← sum_add_distrib]
      constructor
      · exact sum_le_sum fun i hi => mul_le_mul_of_nonneg_left (ih i).1 (positive i hi j)
      · apply sum_le_sum
        intro i hi
        rw [← mul_add]
        exact mul_le_mul_of_nonneg_left (ih i).2 (positive i hi j)
    · simp [lower, remaining, e]

include positive in
/-- Removing some edges without reallocating their weight cannot inflate first visits. -/
theorem deletion (v : I → I → ℝ) (nonneg : ∀ i ∈ s, ∀ j, 0 ≤ v i j)
    (less : ∀ i ∈ s, ∀ j, v i j ≤ w i j) (n : ℕ) (j : I) :
    lower s hit v n j ≤ lower s hit w n j := by
  induction n generalizing j with
  | zero => simp [lower]
  | succ n ih =>
    cases e : hit j
    · simp only [lower, e, Bool.false_eq_true, ↓reduceIte]
      exact sum_le_sum fun i hi => mul_le_mul (less i hi j) (ih i)
        (nonnegative s hit v nonneg n i).1 (positive i hi j)
    · simp [lower, e]

end ResearchLab.FirstVisit
