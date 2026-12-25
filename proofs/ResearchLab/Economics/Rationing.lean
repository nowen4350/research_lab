import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! A linear program with finite ceilings on every decision. Rows and coefficients may
be signed. A dual candidate need only be nonnegative, not exactly optimal. -/

namespace ResearchLab.Rationing

open Finset
variable {I J : Type*}

structure Plan (I J : Type*) where
  rows : Finset I
  choices : Finset J
  a : I → J → ℝ
  rhs : I → ℝ
  cap : J → ℝ
  value : J → ℝ

variable (p : Plan I J)

def Fits (x : J → ℝ) : Prop :=
  (∀ j ∈ p.choices, 0 ≤ x j ∧ x j ≤ p.cap j) ∧
  (∀ i ∈ p.rows, (∑ j ∈ p.choices, p.a i j * x j) ≤ p.rhs i)

def served (x : J → ℝ) := ∑ j ∈ p.choices, p.value j * x j

def cost (y : I → ℝ) (j : J) := ∑ i ∈ p.rows, y i * p.a i j

def upper (y : I → ℝ) :=
  (∑ i ∈ p.rows, y i * p.rhs i) +
  ∑ j ∈ p.choices, max 0 (p.value j - cost p y j) * p.cap j

theorem price_bound {x : J → ℝ} {y : I → ℝ} (fit : Fits p x)
    (nonneg : ∀ i ∈ p.rows, 0 ≤ y i) :
    (∑ j ∈ p.choices, cost p y j * x j) ≤ ∑ i ∈ p.rows, y i * p.rhs i := by
  simp only [cost, Finset.sum_mul]
  rw [Finset.sum_comm]
  apply sum_le_sum
  intro i hi
  simpa only [Finset.mul_sum, mul_assoc] using
    mul_le_mul_of_nonneg_left (fit.2 i hi) (nonneg i hi)

/-- The correction for positive reduced value prices all remaining capacity.
This also covers a price rounded down past a dual constraint. -/
theorem ceiling {x : J → ℝ} {y : I → ℝ} (fit : Fits p x)
    (nonneg : ∀ i ∈ p.rows, 0 ≤ y i) : served p x ≤ upper p y := by
  apply le_trans _ (add_le_add_left (price_bound p fit nonneg) _)
  rw [← sum_add_distrib]
  apply sum_le_sum
  intro j hj
  obtain ⟨hx,hc⟩ := fit.1 j hj
  have first := mul_le_mul_of_nonneg_right
    (le_max_right (0 : ℝ) (p.value j - cost p y j)) hx
  have second := mul_le_mul_of_nonneg_left hc (le_max_left (0 : ℝ) (p.value j - cost p y j))
  rw [sub_mul] at first
  linarith only [first, second]

theorem bracket {x : J → ℝ} {y : I → ℝ} (fit : Fits p x)
    (nonneg : ∀ i ∈ p.rows, 0 ≤ y i) {ε : ℝ}
    (narrow : upper p y ≤ served p x + ε) :
    ∃ z, Fits p z ∧ ∀ w, Fits p w → served p w ≤ served p z + ε :=
  ⟨x, fit, fun _ hw => (ceiling p hw nonneg).trans narrow⟩

theorem relax {x : J → ℝ} (fit : Fits p x) (cap : J → ℝ) (rhs : I → ℝ)
    (more : ∀ j ∈ p.choices, p.cap j ≤ cap j) (loose : ∀ i ∈ p.rows, p.rhs i ≤ rhs i) :
    Fits { p with cap := cap, rhs := rhs } x :=
  ⟨fun j hj => ⟨(fit.1 j hj).1, (fit.1 j hj).2.trans (more j hj)⟩,
    fun i hi => (fit.2 i hi).trans (loose i hi)⟩

end ResearchLab.Rationing
