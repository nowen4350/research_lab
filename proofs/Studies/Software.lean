import ResearchLab.Economics.Capital

namespace Studies.Software

open ResearchLab.Flow ResearchLab.Capital

/-- Ten configurations arrive over two days. Unused acceptance slots expire. -/
def splitBatch (t : Nat) : Nat := if t < 2 then 5 else 0

def early (t : Nat) : Nat := if t = 0 then 11 else 0

def late (t : Nat) : Nat := if t = 1 then 10 else 0

/-- The larger plant has more kits and more slots at every cumulative date.
    It can still accept only five units. The second plant can accept ten. -/
theorem timing_reversal :
    (∀ t ≤ 2, total late t ≤ total early t) ∧ total late 2 < total early 2 ∧
    min 12 (greedy splitBatch early 2) = 5 ∧ min 10 (greedy splitBatch late 2) = 10 := by
  constructor
  · intro t ht
    have cases : t = 0 ∨ t = 1 ∨ t = 2 := by omega
    rcases cases with h | h | h <;> subst t <;> decide
  · decide

/-- In money ticks, 100 available, 10 per unit and 60 or 0 for the design.
    Each equivalence is a statement about every requested integer quantity. -/
theorem design_free (q : Nat) :
    (attainable splitBatch early 2 12 100 60 10 q ↔ q ≤ 4) ∧
    (attainable splitBatch early 2 12 100 0 10 q ↔ q ≤ 5) ∧
    (attainable splitBatch late 2 10 100 60 10 q ↔ q ≤ 4) ∧
    (attainable splitBatch late 2 10 100 0 10 q ↔ q ≤ 10) := by
  have old : ∀ x, affordable 100 60 10 x ↔ x ≤ 4 := by intro x; unfold affordable; omega
  have new : ∀ x, affordable 100 0 10 x ↔ x ≤ 10 := by intro x; unfold affordable; omega
  obtain ⟨_, _, small, large⟩ := timing_reversal
  rw [output_iff _ _ _ _ _ _ _ _ _ old, output_iff _ _ _ _ _ _ _ _ _ new,
      output_iff _ _ _ _ _ _ _ _ _ old, output_iff _ _ _ _ _ _ _ _ _ new, small, large]
  omega

/-- A separate intervention brings day two's work forward. With the fee gone
    it helps the early plant by five units and the late plant by zero. -/
theorem faster :
    let fast := fun t => if t = 0 then 10 else 0
    min 12 (greedy fast early 2) - min 12 (greedy splitBatch early 2) = 5 ∧
    min 10 (greedy fast late 2) - min 10 (greedy splitBatch late 2) = 0 := by
  decide

end Studies.Software
