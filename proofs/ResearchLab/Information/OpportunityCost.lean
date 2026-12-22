import ResearchLab.Information

/-! Decisions that consume one scarce slot. All values are expected losses
in common units. Future losses exclude the immediate costs and the fee. -/
namespace ResearchLab.Information

/-- A slot costs the increase in optimized future loss caused by consuming it. -/
theorem slot_threshold (now after fee keep spend : ℝ) :
    after + fee + spend < now + keep ↔ fee + (spend - keep) < now - after := by
  rw [← sub_lt_iff_lt_add, add_sub_assoc, add_assoc]
  exact fee_threshold now after (fee + (spend - keep))

end ResearchLab.Information
