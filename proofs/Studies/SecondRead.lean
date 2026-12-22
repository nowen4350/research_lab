import ResearchLab.Information.OpportunityCost

namespace Studies.SecondRead

/-- A review can help in isolation yet fail to justify displacing the next case.
Equality gives a tie, so neither choice strictly improves total loss there. -/
theorem displaced_review (initial reviewed readingCost futureIfKept futureIfUsed : ℝ)
    (helps : reviewed + readingCost < initial) :
    (initial + futureIfKept ≤ reviewed + readingCost + futureIfUsed) ↔
      0 < initial - reviewed - readingCost ∧
      initial - reviewed - readingCost ≤ futureIfUsed - futureIfKept := by
  have gain := (ResearchLab.fee_threshold _ _ _).mp helps
  rw [← not_lt, ResearchLab.Information.slot_threshold, not_lt, add_comm readingCost,
    ← sub_le_iff_le_add]
  exact (and_iff_right (sub_pos.mpr gain)).symm

end Studies.SecondRead
