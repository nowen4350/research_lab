import ResearchLab.Economics.Expansion

namespace Studies.Expansion

open ResearchLab.Capital ResearchLab.Flow

/-- All ten requests are ready on day one. The investment adds seven acceptance
slots only on day two. Both lines have ten kits and the same cash terms. -/
def pulse (date units t : Nat) : Nat := if t = date then units else 0

def line (n slots setup charge : Nat) : Nat :=
  expanded (pulse 0 10) (pulse 0 slots) (pulse 1 7) n 10 100 setup 10 charge

def effect (n slots charge : Nat) : Nat :=
  line n slots 0 charge - line n slots 60 charge

/-- At either deadline the larger line can always match the other's output. -/
theorem levels (n setup charge : Nat) : line n 3 setup charge ≤ line n 8 setup charge := by
  apply more_slots_expanded
  intro t _
  unfold pulse
  split <;> decide

theorem early (charge : Nat) :
    effect 1 3 charge = 0 ∧ effect 1 8 charge = 4 := by
  simp [effect, line, expanded, output, greedy, total, pulse]
  omega

/-- The stock ranking never changes. The response ranking changes for exactly
these positive integer project prices, including the upper endpoint. -/
theorem reversal (charge : Nat) :
    effect 2 8 charge < effect 2 3 charge ↔ 1 ≤ charge ∧ charge ≤ 20 := by
  simp [effect, line, expanded, output, greedy, total, pulse]
  omega

theorem projects :
    line 2 3 60 10 = 3 ∧ line 2 8 60 10 = 4 ∧
    line 2 3 0 10 = 9 ∧ line 2 8 0 10 = 9 := by decide

end Studies.Expansion
