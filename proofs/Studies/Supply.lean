import ResearchLab.Information.OpportunityCost
import Mathlib.Tactic.NormNum

namespace Studies.Supply

/-- The two-check shipping policy already nets out its expected check costs.
For an added delay charge on that policy, compare net utility in tenths
(31 versus 10) via negative loss. The example has no later work queue. -/
theorem delay_budget (delay : ℝ) :
    -31 + delay + 0 < -10 + (0 : ℝ) ↔ delay < 21 := by
  rw [ResearchLab.Information.slot_threshold]
  norm_num

end Studies.Supply
