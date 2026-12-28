import ResearchLab.Economics.Corroboration

/-! Synthetic inspection example. The hidden fact occurs in 10,000 of
one million inspections. Each report detects 9,000 with 9,900 false alarms.
There are no historical estimates here. -/
namespace Studies.WorldSignals
open ResearchLab.Corroboration

def present : Row := ⟨10000, 9000, 9000⟩
def absent : Row := ⟨990000, 9900, 9900⟩

theorem identified (x : Nat) :
    compatible present absent 8199 x ↔ 8000 ≤ x ∧ x ≤ 8199 := by
  rw [sharp (t := present) (f := absent) (by simp [Valid, present]) (by simp [Valid, absent])]
  simp [lower, upper, low, high, present, absent]

/-- Exactly which total double counts justify a strict majority on every fit? -/
theorem majority (k : Nat) :
    robust present absent k 1 1 ↔ 8000 ≤ k ∧ k < 16000 := by
  rw [robust_iff (t := present) (f := absent) (by simp [Valid, present]) (by simp [Valid, absent])]
  simp [lower, upper, low, high, present, absent]
  omega

/- Brion and Pattinson, Fig 4c, raw predictions, one print. Present
means the logged Z offset is raised. Counts are checked by world_check.py.
The payoff ratio is illustrative and has no engineering interpretation. -/
def raised : Row := ⟨300, 236, 249⟩
def baseline : Row := ⟨321, 143, 78⟩

theorem printer_range (x : Nat) :
    compatible raised baseline 282 x ↔ 204 ≤ x ∧ x ≤ 236 := by
  rw [sharp (t := raised) (f := baseline) (by simp [Valid, raised]) (by simp [Valid, baseline])]
  simp [lower, upper, low, high, raised, baseline]

/-- All integer values on both sides of the decision boundary are attainable. -/
theorem printer_gain (x : Nat) :
    compatible raised baseline 282 x ∧ 4 * (282 - x) < x ↔ 226 ≤ x ∧ x ≤ 236 := by
  rw [printer_range]
  omega

/-- Over all completions, the worst-case false count is 78. -/
theorem printer_robust (gain cost : Nat) :
    robust raised baseline 282 gain cost ↔ cost * 78 < gain * 204 := by
  rw [robust_iff (t := raised) (f := baseline) (by simp [Valid, raised]) (by simp [Valid, baseline])]
  simp [lower, upper, low, high, raised, baseline]

end Studies.WorldSignals
