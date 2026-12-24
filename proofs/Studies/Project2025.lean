import ResearchLab.Information.RateAudit

namespace Studies.Project2025

open ResearchLab.RateAudit

/-- Conditional on the two route denominators and the operative labels
of the December 22 tracker export. Membership cannot be revised. -/
theorem operative_threshold (k : Nat) :
    CanErase 70 263 5 102 k ↔ 23 ≤ k := by
  rw [erase_iff (by decide) (by decide)]
  simp only [show max 263 102 = 263 by decide]
  omega

/-- Only direct matches in the same two stages count as hits. -/
theorem direct_threshold (k : Nat) :
    CanErase 44 263 4 102 k ↔ 14 ≤ k := by
  rw [erase_iff (by decide) (by decide)]
  simp only [show max 263 102 = 263 by decide]
  omega

/-- The narrower completed stage alone loses its lead with one edit. -/
theorem completion_threshold (k : Nat) :
    CanErase 5 263 1 102 k ↔ 1 ≤ k := by
  rw [erase_iff (by decide) (by decide)]
  simp only [show max 263 102 = 263 by decide]
  omega

end Studies.Project2025
