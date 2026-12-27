import Mathlib.Data.Nat.Basic

/-! Entry by identical candidates, with a finite number of review places.
Each place has a private value v. A candidate pays c even on failure. The
queue contains h existing applicants and up to m additional applicants. -/

namespace ResearchLab.FreeEntry

/-- A candidate weakly prefers to enter at total attendance j > 0.
The admission probability is min(1, k/j). -/
def willing (c v k j : ℕ) : Prop := c ≤ v ∧ j * c ≤ k * v

/-- A pure equilibrium count, with indifference resolved in favor of entry. -/
def stable (h m c v k n : ℕ) : Prop :=
  n ≤ m ∧ (0 < n → willing c v k (h + n)) ∧
    (n < m → ¬ willing c v k (h + n + 1))

def entrants (h m c v k : ℕ) : ℕ :=
  if c ≤ v then min m (k*v/c - h) else 0

/-- The number is unique even when the identities of entrants are not. -/
theorem solve {h m c v k n : ℕ} (hc : 0 < c) :
    stable h m c v k n ↔ n = entrants h m c v k := by
  unfold stable willing entrants
  rw [← Nat.le_div_iff_mul_le hc, ← Nat.le_div_iff_mul_le hc]
  split <;> omega

end ResearchLab.FreeEntry
