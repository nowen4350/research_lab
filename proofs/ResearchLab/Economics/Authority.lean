import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! The chance p of an authority using force after resistance is public
and fixed before the sponsor chooses. No empirical value is asserted. -/
namespace ResearchLab.Authority
noncomputable section

/-- b is what the claimant keeps without enforcement. h is harm if it occurs.
The claimant yields when indifferent. -/
def resists (b h p : ℝ) : Prop := 0 < (1-p)*b - p*h

/-- c is paid upon invoking authority. The incident charge s is due only
if force is used. The sponsor prefers ordinary settlement on a tie. -/
def invokes (b h s c p : ℝ) : Prop :=
  if 0 < (1-p)*b - p*h then c < p*(b-s) else c < b

/-- Probability of an incident in a single dispute. -/
def incidence (b h s c p : ℝ) : ℝ :=
  if 0 < (1-p)*b - p*h then (if c < p*(b-s) then p else 0) else 0

theorem window {b h s c p : ℝ} (cost : 0 ≤ c) (stake : 0 < b - s)
    (both : 0 < b + h) :
    0 < incidence b h s c p ↔ c / (b-s) < p ∧ p < b / (b+h) := by
  have upper : 0 < (1-p)*b - p*h ↔ p < b/(b+h) := by
    rw [lt_div_iff₀ both]
    constructor <;> intro <;> linarith
  rw [← upper, div_lt_iff₀ stake, incidence]
  split
  · next yes =>
      split
      · next profitable =>
          have hp : 0 < p := pos_of_mul_pos_left (lt_of_le_of_lt cost profitable) stake.le
          exact iff_of_true hp ⟨profitable, yes⟩
      · next no => simp [no]
  · next no => simp [no]

/-- At a fixed response probability, cutting the invocation cost cannot
lower the incident rate. This statement ceases to apply if p changes. -/
theorem cheaper {b h s c d p : ℝ} (cut : d ≤ c) (prob : 0 ≤ p) :
    incidence b h s c p ≤ incidence b h s d p := by
  unfold incidence
  split
  · split
    · next yes => rw [if_pos (lt_of_le_of_lt cut yes)]
    · split <;> simp [prob]
  · exact le_rfl

theorem silent {b h s c p : ℝ} (both : 0 < b + h) (credible : b/(b+h) ≤ p)
    (gain : c < b) :
    invokes b h s c p ∧ ¬resists b h p ∧ incidence b h s c p = 0 := by
  rw [div_le_iff₀ both] at credible
  have no : ¬0 < (1-p)*b - p*h := by linarith
  simp [invokes, resists, incidence, no, gain]

end
end ResearchLab.Authority
