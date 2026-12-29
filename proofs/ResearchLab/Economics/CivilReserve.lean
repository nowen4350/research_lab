import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Any allocation in the wider world must balance each class at home.
A weighted sum of these inequalities gives a bound without solving the
other countries' allocation problems. The weights need not be prices. -/
namespace ResearchLab.CivilReserve
open Finset

variable {I : Type*} (s : Finset I) (w : I → ℚ)

def cost (v : I → ℚ) : ℚ := ∑ i ∈ s, w i * v i

/-- At most the positive net contribution of each producer can pay for final uses. -/
def credit (cap : I → ℚ) (used : I → I → ℚ) : ℚ :=
  ∑ j ∈ s, max 0 (w j * cap j - ∑ i ∈ s, w i * used i j)

theorem bound (cap : I → ℚ) (used : I → I → ℚ) (services equipment foreign x : I → ℚ)
    (f g r : ℚ) (hw : ∀ i ∈ s, 0 ≤ w i) (hx : ∀ j ∈ s, 0 ≤ x j ∧ x j ≤ 1)
    (balance : ∀ i ∈ s, f * services i + g * equipment i + (∑ j ∈ s, used i j * x j)
        ≤ cap i * x i + r * foreign i) :
    f * cost s w services + g * cost s w equipment ≤ credit s w cap used + r * cost s w foreign := by
  have pay := Finset.sum_le_sum (s := s) fun i hi =>
    mul_le_mul_of_nonneg_left (balance i hi) (hw i hi)
  have move : (∑ i ∈ s, w i * (∑ j ∈ s, used i j * x j)) =
      ∑ j ∈ s, (∑ i ∈ s, w i * used i j) * x j := by
    simp_rw [Finset.mul_sum, Finset.sum_mul, mul_assoc]
    rw [Finset.sum_comm]
  have priced (v : I → ℚ) (z : ℚ) :
      (∑ i ∈ s, w i * (z * v i)) = z * cost s w v := by
    unfold cost
    rw [Finset.mul_sum]
    exact Finset.sum_congr rfl fun i _ => by ring
  have saved : (∑ i ∈ s, w i * (cap i * x i)) -
      (∑ j ∈ s, (∑ i ∈ s, w i * used i j) * x j) ≤ credit s w cap used := by
    rw [← Finset.sum_sub_distrib]
    refine Finset.sum_le_sum fun j hj => ?_
    rw [← mul_assoc, ← sub_mul]
    have pos := hx j hj
    exact (mul_le_mul_of_nonneg_right (le_max_right 0 _) pos.1).trans
      (mul_le_of_le_one_right (le_max_left 0 _) pos.2)
  simp only [mul_add, Finset.sum_add_distrib] at pay
  rw [move, priced services, priced equipment, priced foreign] at pay
  linarith only [pay, saved]

end ResearchLab.CivilReserve
