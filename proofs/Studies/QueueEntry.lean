import ResearchLab.Economics.Exposure
import ResearchLab.Economics.FreeEntry

/-! Two published application groups and a separate hypothetical contest.
The score margins constrain a hidden cross-tabulation, not physical output. -/

namespace Studies.QueueEntry
open ResearchLab.Exposure ResearchLab.FreeEntry

/-- Number of failures and passes in eligible score bins, then design maxima. -/
def full : List Nat := [40, 97, 130]
def energy : List Nat := [4, 38, 39]

theorem full_range (x : Nat) : Fits 40 97 130 x ↔ 33 ≤ x ∧ x ≤ 40 := by
  rw [interval]
  omega

theorem energy_range (x : Nat) : Fits 4 38 39 x ↔ 1 ≤ x ∧ x ≤ 4 := by
  rw [interval]
  omega

/-- Both ranges can be attained in the relaxed allocation problem. -/
theorem endpoints_possible :
    (Fits 40 97 130 33 ∧ Fits 40 97 130 40) ∧
    (Fits 4 38 39 1 ∧ Fits 4 38 39 4) :=
  ⟨endpoints _ _ _ (by decide), endpoints _ _ _ (by decide)⟩

/-- Hypothetical game with 100 pre-existing applications and two review budgets. -/
theorem entry_change (a b : Nat) :
    (stable 100 10000 1100 1000 100 a ∧ stable 100 10000 101 1000 200 b) ↔
    a = 0 ∧ b = 1880 := by
  rw [solve (by decide), solve (by decide)]
  rfl

end Studies.QueueEntry
