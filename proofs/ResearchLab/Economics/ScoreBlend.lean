import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Ring

/-! Conditional certificates for blending competing forecasts on fixed records.
The input on a row is the probability assigned to the outcome that occurred.
One set of weights must be used for the entire panel. -/

namespace ResearchLab.ScoreBlend

open Finset

variable {I J : Type*} (s : Finset I) (t : Finset J) (w : J → ℝ)
  (p : I → ℝ) (q : J → I → ℝ)

/-- Unallocated weight stays at the reference forecast, which can itself be a mixture. -/
noncomputable def blend (i : I) : ℝ := p i + ∑ j ∈ t, w j * (q j i - p i)

theorem feasible (i : I) (hw : ∀ j ∈ t, 0 ≤ w j) (h : ∑ j ∈ t, w j ≤ 1)
    (hp : 0 < p i) (hq : ∀ j ∈ t, 0 < q j i) : 0 < blend t w p q i := by
  unfold blend
  simp_rw [mul_sub, sum_sub_distrib]
  rw [← sum_mul]
  have b := sum_nonneg (s := t) fun j hj => mul_nonneg (hw j hj) (hq j hj).le
  rcases h.lt_or_eq with l|e
  · have c := mul_lt_mul_of_pos_right l hp
    linarith
  · have pos : 0 < ∑ j ∈ t, w j * q j i := by
      by_contra! hf
      have zero := (sum_eq_zero_iff_of_nonneg
        (fun j hj => mul_nonneg (hw j hj) (hq j hj).le)).mp (le_antisymm hf b)
      have zw : ∑ j ∈ t, w j = 0 :=
        sum_eq_zero fun j hj => (mul_eq_zero.mp (zero j hj)).resolve_right (hq j hj).ne'
      linarith
    rw [e]
    linarith

noncomputable def slope (a : I → ℝ) (j : J) : ℝ :=
  ∑ i ∈ s, a i * (q j i - p i)

/-- Any row-wise upper supporting line produces a single bound for the entire simplex. -/
theorem tangent (a : I → ℝ) (f : ℝ → ℝ)
    (support : ∀ i ∈ s, f (blend t w p q i) - f (p i) ≤ a i * (blend t w p q i - p i)) :
    ∑ i ∈ s, (f (blend t w p q i) - f (p i)) ≤ ∑ j ∈ t, w j * slope s p q a j := by
  refine (sum_le_sum support).trans_eq ?_
  simp only [blend, add_sub_cancel_left, slope, mul_sum]
  rw [sum_comm]
  exact sum_congr rfl fun j _ => sum_congr rfl fun i _ => mul_left_comm _ _ _

theorem ceiling (a : I → ℝ) (c : J → ℝ) (hw : ∀ j ∈ t, 0 ≤ w j)
    (hc : ∀ j ∈ t, slope s p q a j ≤ c j) :
    ∑ j ∈ t, w j * slope s p q a j ≤ ∑ j ∈ t, w j * c j :=
  sum_le_sum fun j hj => mul_le_mul_of_nonneg_left (hc j hj) (hw j hj)

/-- A nonpositive directional certificate for each column rules out *all*
mixtures with common weights, including weights selected after seeing the labels. -/
theorem log_bound (hw : ∀ j ∈ t, 0 ≤ w j) (h : ∑ j ∈ t, w j ≤ 1)
    (hp : ∀ i ∈ s, 0 < p i) (hq : ∀ j ∈ t, ∀ i ∈ s, 0 < q j i) :
    ∑ i ∈ s, (Real.log (blend t w p q i) - Real.log (p i)) ≤
      ∑ j ∈ t, w j * slope s p q (fun i => (p i)⁻¹) j := by
  refine tangent s t w p q _ _ ?_
  intro i hi
  have hpi := hp i hi
  have hb := feasible t w p q i hw h hpi (fun j hj => hq j hj i hi)
  rw [← Real.log_div hb.ne' hpi.ne']
  apply (Real.log_le_sub_one_of_pos (div_pos hb hpi)).trans_eq
  field_simp

/-- Complementary lower certificate when a different labeling permits improvement. -/
theorem log_floor (v : I → ℝ) (hp : ∀ i ∈ s, 0 < p i) (hv : ∀ i ∈ s, 0 < v i) :
    ∑ i ∈ s, (1 - p i / v i) ≤ ∑ i ∈ s, (Real.log (v i) - Real.log (p i)) := by
  apply sum_le_sum
  intro i hi
  rw [← Real.log_div (hv i hi).ne' (hp i hi).ne']
  simpa only [inv_div] using Real.one_sub_inv_le_log_of_pos (div_pos (hv i hi) (hp i hi))

/-- For a binary outcome the squared probability error is (1 - mass on truth)². -/
theorem brier_bound :
    ∑ i ∈ s, ((1 - p i)^2 - (1 - blend t w p q i)^2) ≤
      ∑ j ∈ t, w j * slope s p q (fun i => 2*(1-p i)) j := by
  have h := tangent s t w p q (fun i => 2*(1-p i)) (fun x => -((1 - x)^2))
    (by intro i hi; nlinarith [sq_nonneg (blend t w p q i - p i)])
  simpa only [neg_sub_neg] using h

/-- To test squared-error optimality on a line between two models, retain just
two inner products per alternative and the corresponding two for the line.
This form allows the inner products to be encoded in squared integer ticks. -/
theorem projection (u v : I → ℝ) (r κ a b c d : ℝ)
    (hh : κ * (∑ i ∈ s, (1-p i) * u i) = a)
    (h2 : κ * (∑ i ∈ s, u i ^ 2) = b)
    (hc : κ * (∑ i ∈ s, (1-p i) * (v i-p i)) = c)
    (hd : κ * (∑ i ∈ s, u i * (v i-p i)) = d)
    (hr : r*b = a) :
    κ * (∑ i ∈ s, 2*(1-(p i + r*u i)) * (v i-(p i + r*u i))) = 2*(c-r*d) := by
  have expand : ∀ i, 2*(1-(p i + r*u i)) * (v i-(p i + r*u i)) =
      2 * (((1-p i)*(v i-p i) - r * (u i*(v i-p i))) -
        r*((1-p i)*u i) + r^2*(u i^2)) := by
    intro i
    ring
  simp only [expand, ← mul_sum, sum_add_distrib, sum_sub_distrib]
  rw [← hc, ← hd]
  linear_combination -2*r*hh + 2*r^2*h2 + 2*r*hr

end ResearchLab.ScoreBlend
