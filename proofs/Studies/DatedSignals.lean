import ResearchLab.Economics.VerifiedSignal

namespace Studies.DatedSignals

open ResearchLab.VerifiedSignal

/-- Toy example. Reporting ten verified units confers four payoff units.
Difficulty differs by type, and old units may be reused for free. -/
def effort (old : Nat) (s : Bool) : Int :=
  (if s then 1 else 2) * (↑(10-old) : Int)

theorem least (old budget : Nat) (s : Bool) :
    (∃ prior ≤ old, ∃ newUnits, prior + newUnits = 10 ∧
      (if s then 1 else 2) * newUnits ≤ budget) ↔ effort old s ≤ budget := by
  rw [minimum_cost]
  cases s <;> simp [effort] <;> omega

/-- With too little legacy capacity even the high type prefers silence.
With too much, even the low type would imitate a successful signal. -/
theorem window (old : Nat) (w : Bool → Nat) (pos : ∀ s, 0 < w s) :
    (∃ send act, Stable (fun _ => 4) (effort old) w send act ∧
      act (send false) ≠ act (send true)) ↔ 6 ≤ old ∧ old ≤ 8 := by
  rw [possible _ _ _ pos (by decide) (by simp [effort]; omega)]
  simp [effort]
  omega

theorem also_silent (old : Nat) (w : Bool → Nat) (best : Bool) (major : ∀ s, w s ≤ w best) :
    Stable (fun _ => 4) (effort old) w (fun _ => false) (fun _ => best) := by
  refine silent _ _ _ ?_ best major
  intro s
  cases s <;> simp [effort] <;> omega

/-- A use counter aggregates sessions. Without a valid cap on sessions
at older sites, it permits all sessions to come from those sites. -/
theorem use_limit (oldLimit : Nat) :
    (∃ old ≤ oldLimit, old + 0 = 49378) ↔ 49378 ≤ oldLimit := by
  rw [interval]
  omega

/-- Conditional on rounding to the nearest hundred vehicles or a smaller
error. A strict goal requires at least one unit above 1.2 million. -/
theorem goal (early late extra : Nat)
    (e : 1286750 ≤ early) (l : late ≤ 1161150)
    (met : 1200000 < late + extra) :
    1200000 < early ∧ 38851 ≤ extra := by omega

/-- Matching the headline is compatible with two distinct changes of scope.
Neither arithmetic identity selects the correct number of operational ports. -/
theorem bridge :
    489 + 10 + 16 = 515 ∧ 515 + 12 - 4 = 523 ∧ 523 - 8 = 515 := by decide

end Studies.DatedSignals
