import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.Linarith

/-! Fixed recipes and a signed vector of orders net of surviving imports.
Finite iterations certify lower bounds even if no solution exists. -/
namespace ResearchLab.OrderFloor

open Finset
variable {I : Type*} (classes : Finset I) (a : I → I → ℝ) (d : I → ℝ)

noncomputable def needed (x : I → ℝ) (i : I) :=
  (∑ j ∈ classes, a i j * x j) + d i

def Adequate (x : I → ℝ) : Prop :=
  ∀ i ∈ classes, 0 ≤ x i ∧ needed classes a d x i ≤ x i

noncomputable def stage : ℕ → I → ℝ
  | 0 => fun _ => 0
  | n+1 => fun i => max 0 (needed classes a d (stage n) i)

theorem ordered {x z : I → ℝ} (coeff : ∀ i ∈ classes, ∀ j ∈ classes, 0 ≤ a i j)
    (le : ∀ j ∈ classes, x j ≤ z j) (i : I) (hi : i ∈ classes) :
    needed classes a d x i ≤ needed classes a d z i :=
  add_le_add_left (sum_le_sum (fun j hj =>
    mul_le_mul_of_nonneg_left (le j hj) (coeff i hi j hj))) _

theorem lower (coeff : ∀ i ∈ classes, ∀ j ∈ classes, 0 ≤ a i j)
    {x : I → ℝ} (fits : Adequate classes a d x) (n : ℕ) :
    ∀ i ∈ classes, stage classes a d n i ≤ x i := by
  induction n with
  | zero => exact fun i hi => (fits i hi).1
  | succ n ih =>
    intro i hi
    rw [stage]
    exact max_le (fits i hi).1
      ((ordered classes a d coeff ih i hi).trans (fits i hi).2)

/-- Iterates rounded down are still lower bounds. A top grid point
is feasible once it dominates the unrounded update. -/
theorem rounded (coeff : ∀ i ∈ classes, ∀ j ∈ classes, 0 ≤ a i j)
    (x : ℕ → I → ℝ) (start : ∀ i ∈ classes, x 0 i = 0)
    (step : ∀ n i, i ∈ classes → x (n+1) i ≤ max 0 (needed classes a d (x n) i))
    (n : ℕ) : ∀ i ∈ classes, x n i ≤ stage classes a d n i := by
  induction n with
  | zero => intro i hi; rw [start i hi,stage]
  | succ n ih =>
    intro i hi
    rw [stage]
    exact (step n i hi).trans (max_le_max le_rfl (ordered classes a d coeff ih i hi))

theorem grid_bound (coeff : ∀ i ∈ classes, ∀ j ∈ classes, 0 ≤ a i j)
    (x : ℕ → I → ℝ) (start : ∀ i ∈ classes, x 0 i = 0)
    (step : ∀ n i, i ∈ classes → x (n+1) i ≤ max 0 (needed classes a d (x n) i))
    (n : ℕ) (z : I → ℝ)
    (top : ∀ i ∈ classes, max 0 (needed classes a d z i) ≤ z i) :
    Adequate classes a d z ∧
      ∀ y, Adequate classes a d y → ∀ i ∈ classes, x n i ≤ y i :=
  ⟨fun i hi => max_le_iff.mp (top i hi),fun _ h i hi =>
    (rounded classes a d coeff x start step n i hi).trans (lower classes a d coeff h n i hi)⟩

/-- Correct a lower iterate by any nonnegative allowance that covers both
its residual and the requirements of producing the allowance itself. -/
theorem correct (n : ℕ) (v : I → ℝ)
    (positive : ∀ i ∈ classes, 0 ≤ v i)
    (covers : ∀ i ∈ classes,
      stage classes a d (n+1) i + (∑ j ∈ classes, a i j * v j) ≤
        stage classes a d n i + v i) :
    Adequate classes a d (fun i => stage classes a d n i + v i) := by
  intro i hi
  constructor
  · apply add_nonneg _ (positive i hi)
    cases n with
    | zero => exact le_rfl
    | succ n => rw [stage]; exact le_max_left _ _
  · have h := covers i hi
    have bound : needed classes a d (stage classes a d n) i ≤
        stage classes a d (n+1) i := by
      rw [stage]
      exact le_max_right _ _
    unfold needed at *
    simp only [mul_add, sum_add_distrib]
    linarith only [bound,h]

/-- A zero baseline cannot supply a positive lower requirement through
any finite multiplicative expansion. -/
theorem absent (coeff : ∀ i ∈ classes, ∀ j ∈ classes, 0 ≤ a i j)
    (n : ℕ) (i : I) (hi : i ∈ classes) (pos : 0 < stage classes a d n i)
    (base : I → ℝ) (empty : base i = 0) (k : ℝ) :
    ¬ ∃ x, Adequate classes a d x ∧ ∀ j ∈ classes, x j ≤ k * base j := by
  rintro ⟨x,h,b⟩
  have bad := pos.trans_le ((lower classes a d coeff h n i hi).trans (b i hi))
  simp [empty] at bad

/-- Retain fraction r of the stated ceiling. Output is u times ceiling. -/
theorem twice (c u r : ℚ) (pos : 0 < c) :
    2*(u*c) ≤ r*c ↔ 2*u ≤ r := by
  rw [← mul_assoc, mul_le_mul_iff_left₀ pos]

end ResearchLab.OrderFloor
