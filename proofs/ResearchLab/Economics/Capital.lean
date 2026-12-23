import ResearchLab.Economics.Flow

namespace ResearchLab.Capital

open ResearchLab.Flow

/-- Money is in integer ticks. A common setup charge is due once for any
    positive run. The remaining charge is per accepted unit. -/
def affordable (budget setup price q : Nat) : Prop :=
  q = 0 ∨ setup + price * q ≤ budget

/-- Every completed job consumes one already compatible kit by the deadline.
    Waiting is free. Only the total bill and final kit count constrain assembly. -/
def attainable (a c : Nat → Nat) (n kits budget setup price q : Nat) : Prop :=
  ∃ d, Feasible a c n d ∧ d n = q ∧ d n ≤ kits ∧ affordable budget setup price (d n)

/-- A schedule exists exactly when all three tests pass. Even if the bill is
    zero, no choice of schedule can relax the physical or temporal limits. -/
theorem attainable_iff (a c : Nat → Nat) (n kits budget setup price q : Nat) :
    attainable a c n kits budget setup price q ↔
      q ≤ kits ∧ affordable budget setup price q ∧
      ∀ t ≤ n, q + total c t ≤ total a t + total c n := by
  rw [← deadline_iff]
  constructor
  · rintro ⟨d, ok, rfl, stock, paid⟩
    exact ⟨stock, paid, optimal ok⟩
  · rintro ⟨stock, paid, bound⟩
    have eq : min (greedy a c n) q = q := Nat.min_eq_right bound
    exact ⟨_, capped_feasible a c n q, eq, eq.symm ▸ stock, by rwa [eq]⟩

/-- The most one could pay for a reusable design to reach a positive target.
    Keep the variable bill test because subtraction on Nat saturates at zero. -/
theorem setup_limit (a c : Nat → Nat) (n kits budget setup price q : Nat) (hq : 0 < q) :
    attainable a c n kits budget setup price q ↔
    q ≤ min kits (greedy a c n) ∧ price * q ≤ budget ∧ setup ≤ budget - price * q := by
  rw [attainable_iff, ← deadline_iff, affordable]
  omega

/-- If the largest affordable quantity is f, a plan attaining it may still
    miss the deadline. The physical and financial ceilings combine by minimum. -/
theorem output_iff (a c : Nat → Nat) (n kits budget setup price f q : Nat)
    (funding : ∀ x, affordable budget setup price x ↔ x ≤ f) :
    attainable a c n kits budget setup price q ↔ q ≤ min f (min kits (greedy a c n)) := by
  rw [attainable_iff, funding, ← deadline_iff]
  omega

/-- Additional feasible units from changing a common funding limit. -/
def gain (old new capacity : Nat) : Nat := min new capacity - min old capacity

/-- Exactly when the better-equipped system gains strictly more units.
    Neither a positive cost reduction nor more capacity alone suffices. -/
theorem larger_gain_iff (old new low high : Nat) :
    gain old new low < gain old new high ↔
      old < new ∧ low < high ∧ old < high ∧ low < new := by
  unfold gain
  omega

/-- No distributional assumption. A strict ranking that holds for every
    pairing in two closed, nonempty capacity intervals can be checked at
    the first upper and second lower endpoints. -/
theorem robust_gain_iff (old new l₁ u₁ l₂ u₂ : Nat) (first : l₁ ≤ u₁) (second : l₂ ≤ u₂) :
    (∀ x, l₁ ≤ x → x ≤ u₁ → ∀ y, l₂ ≤ y → y ≤ u₂ → gain old new x < gain old new y) ↔
      gain old new u₁ < gain old new l₂ := by
  constructor
  · exact fun h => h u₁ first (Nat.le_refl _) l₂ (Nat.le_refl _) second
  · intro h x _ hx y hy _
    unfold gain at *
    omega

end ResearchLab.Capital
