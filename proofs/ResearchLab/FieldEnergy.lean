import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! The quadratic cost of adding fixed potentials on the same weighted mesh. -/
namespace ResearchLab.FieldEnergy

variable {ι : Type*}

/-- Each edge occurs once. At unit drive this is twice the stored energy. -/
def energy (edges : Finset ι) (w a : ι → ℝ) : ℝ :=
  ∑ j ∈ edges, w j * (a j) ^ 2

/-- The old field paired with the change. At stationarity this vanishes
for perturbations that preserve the old prescribed potentials. -/
def crossTerm (edges : Finset ι) (w a b : ι → ℝ) : ℝ :=
  ∑ j ∈ edges, w j * a j * (b j - a j)

theorem difference (edges : Finset ι) (w a b : ι → ℝ) :
    energy edges w b - energy edges w a =
      energy edges w (fun j => b j - a j) + 2 * crossTerm edges w a b := by
  unfold energy crossTerm
  rw [Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_sub_distrib]
  apply Finset.sum_congr rfl
  intro j _
  ring

/-- Even an approximate solve admits a one-sided comparison when the
first variation is bounded. -/
theorem perturbation (edges : Finset ι) (w a b : ι → ℝ) (err : ℝ)
    (hw : ∀ j ∈ edges, 0 ≤ w j)
    (bound : -err ≤ crossTerm edges w a b) :
    energy edges w a ≤ energy edges w b + 2 * err := by
  have nonneg : 0 ≤ energy edges w (fun j => b j - a j) := by
    exact Finset.sum_nonneg fun j hj => mul_nonneg (hw j hj) (sq_nonneg _)
  linarith only [difference edges w a b, nonneg, bound]

theorem clamp (edges : Finset ι) (w a b : ι → ℝ)
    (hw : ∀ j ∈ edges, 0 ≤ w j)
    (stationary : crossTerm edges w a b = 0) :
    energy edges w a ≤ energy edges w b := by
  simpa using perturbation edges w a b 0 hw (by simp [stationary])

end ResearchLab.FieldEnergy
