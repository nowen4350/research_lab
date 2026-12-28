import Mathlib.Data.Real.Basic
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset

/-! Compare two consecutive stocks by age. The same nonnegative age weights
are applied to the two shipment histories. Birth cohorts need not be equal. -/
namespace ResearchLab.AgeProfile

/-- Growing every input by a common lower factor grows any fixed positive
linear aggregate by at least that factor. Older vintages can be discarded
in the second period. Only the covered ages enter the initial lower bound. -/
theorem floor_bound {n : ℕ} (x y w : Fin n → ℝ) {g covered : ℝ}
    (hg : 0 ≤ g) (hw : ∀ i, 0 ≤ w i) (step : ∀ i, g * x i ≤ y i)
    (h : covered ≤ ∑ i, w i * x i) : g * covered ≤ ∑ i, w i * y i := by
  apply (mul_le_mul_of_nonneg_left h hg).trans
  rw [Finset.mul_sum]
  exact Finset.sum_le_sum fun i _ => by
    rw [mul_left_comm]
    exact mul_le_mul_of_nonneg_left (step i) (hw i)

/-- A fit may explain a deficit by losses outside the age model. -/
def Fits (g covered upper extra : ℝ) : Prop :=
  ∃ (n : ℕ) (x y w : Fin n → ℝ), (∀ i, 0 ≤ w i) ∧ (∀ i, g * x i ≤ y i) ∧
    covered ≤ ∑ i, w i * x i ∧ (∑ i, w i * y i) ≤ upper + extra

theorem deficit {g covered upper extra : ℝ} (hg : 0 ≤ g)
    (fit : Fits g covered upper extra) : g * covered - upper ≤ extra := by
  obtain ⟨_, x, y, w, hw, step, start, finish⟩ := fit
  rw [sub_le_iff_le_add, add_comm extra]
  exact (floor_bound x y w hg hw step start).trans finish

end ResearchLab.AgeProfile
