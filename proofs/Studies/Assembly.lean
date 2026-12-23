import ResearchLab.Economics.Reserves

namespace Studies.Assembly

open ResearchLab.Reserves

/-- One unit due on A at date 0 and one on B at date 1. A's dedicated
part arrives at date 1. B has no dedicated part. Either line can use the
same type of backup part. All backup stock is available from date 0. -/
theorem late_part (stock : Nat) :
    let a := fun t : Nat => 1 - min t 1
    let b := fun t : Nat => min t 1
    (∀ t ≤ 1, a t + b t ≤ 1) ∧ (Fits a b (fun _ => stock) 1 ↔ 2 ≤ stock) := by
  dsimp
  constructor
  · intro t _
    omega
  · rw [fits_iff]
    constructor
    · intro h
      exact h 1 (by decide)
    · intro h t ht
      have : t = 0 ∨ t = 1 := by omega
      rcases this with rfl | rfl <;> simp [required] <;> omega

/-- Qualifying A's part one period earlier changes no end supply totals. -/
theorem early_part (stock : Nat) :
    Fits (fun _ => 0) (fun t => min t 1) (fun _ => stock) 1 ↔ 1 ≤ stock := by
  rw [fits_iff]
  constructor
  · intro h
    exact h 1 (by decide)
  · intro h t ht
    have : t = 0 ∨ t = 1 := by omega
    rcases this with rfl | rfl <;> simp [required] <;> omega

end Studies.Assembly
