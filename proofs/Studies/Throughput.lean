import ResearchLab.Economics.TimeRecovery

/-! One hypothetical fixed-work comparison. Normalize the original calendar
to 1000 × 1000 × 600 ticks. The downtime is 65 per 1000. An affected share
of that downtime, in thousandths, falls from 600 to 8 equal time units.
Assume no overlap, unchanged good fraction, and no downstream constraint. -/
namespace Studies.Throughput
open ResearchLab.TimeRecovery

theorem crossover (k : Nat) :
    matchesRate 220 10 (1000 * 1000 * 600) (65 * k * (600 - 8)) ↔ 678 ≤ k := by
  rw [threshold]
  omega

/-- Same condition, granting instantaneous recovery on affected events. -/
theorem instant (k : Nat) :
    matchesRate 220 10 (1000 * 1000 * 600) (65 * k * 600) ↔ 669 ≤ k := by
  rw [threshold]
  omega

/-- One disclosed coater project, in hundredths of a month. If the
post-dispatch interval stays fixed, no shortening of manufacture alone
can reach the supplier's 2023 machine-weighted mean total. -/
theorem late (cut : Nat) : 1967 < (547 - cut) + 2580 := by omega

end Studies.Throughput
