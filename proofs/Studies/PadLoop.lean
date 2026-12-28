import ResearchLab.FieldEnergy
import Mathlib.Tactic.NormNum

/-! Coupling to two different AC returns on an inverting converter. -/
namespace Studies.PadLoop
open ResearchLab.FieldEnergy

/-- At the same drive, if the added clamp increases one partial
capacitance, the other can fall even while their total increases. Two-edge
network with a unit coupling from the switch to a junction and a unit
coupling from there to system ground, plus the second return at the junction. -/
theorem split_example :
    let a : Bool → ℝ := fun _ => 1 / 2
    let b : Bool → ℝ := fun j => if j then 1 else 0
    let w : Bool → ℝ := fun _ => 1
    let edges : Finset Bool := {true, false}
    crossTerm edges w a b = 0 ∧ energy edges w a < energy edges w b ∧
      w false * b false < w false * a false := by
  norm_num [energy, crossTerm, Finset.sum_insert]

/-- For a fixed positive slew, absorb the slope into each positive weight.
g is the system ground coupling and r the chip reference coupling. -/
def worst (x y g r : ℝ) := max (x * g) (y * r)

/-- The new maximum is smaller exactly when the rising branch stays under
the previous value of the falling branch. No claim of equal impedances. -/
theorem crossover (x y g₀ g₁ r₀ r₁ : ℝ) (hx : 0 < x) (hy : 0 < y)
    (hg : g₁ < g₀) (hr : r₀ < r₁) :
    worst x y g₁ r₁ < worst x y g₀ r₀ ↔ y * r₁ < x * g₀ := by
  have a := mul_lt_mul_of_pos_left hg hx
  have b := mul_lt_mul_of_pos_left hr hy
  unfold worst
  constructor
  · intro h
    have step := lt_of_le_of_lt (le_max_right _ _) h
    exact (lt_max_iff.mp step).resolve_right (not_lt.mpr b.le)
  · intro h
    exact lt_of_lt_of_le (max_lt a h) (le_max_left _ _)

/-- Reverse the decision criterion under the same assumptions. -/
theorem reversal (x y g₀ g₁ r₀ r₁ : ℝ) (hx : 0 < x) (hy : 0 < y)
    (hg : g₁ < g₀) (hr : r₀ < r₁) :
    worst x y g₀ r₀ < worst x y g₁ r₁ ↔ x * g₀ < y * r₁ := by
  simpa [worst, max_comm] using crossover y x r₁ r₀ g₁ g₀ hy hx hr hg

end Studies.PadLoop
