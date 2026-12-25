import Mathlib.Data.Int.Basic

/-! Signed flows on one common horizon in an integer unit. A draw is
positive when stocks fall, a build is positive when they rise. -/
namespace ResearchLab.Adjustment

theorem accounting (plannedSupply actualSupply plannedUse actualUse loss : ℤ) :
    let gap := plannedSupply - actualSupply
    let outside := loss - gap
    let missed := plannedUse - actualUse
    let build := plannedSupply - plannedUse
    let draw := actualUse - actualSupply
    loss = outside + missed + build + draw := by
  dsimp only
  omega

/-- If the count is revised up by e, the use shortfall inferred
from unchanged production and counterfactual falls by e. -/
theorem substitution (gap planned draw missed correction : ℤ)
    (same : gap = planned + draw + missed) :
    gap - planned - (draw + correction) = missed - correction := by omega

/-- With a positive gap, when is more than half assigned to lower use? -/
theorem majority (gap planned draw missed : ℤ) (same : gap = planned + draw + missed) :
    gap < 2 * missed ↔ 2 * draw < gap - 2 * planned := by omega

/-- No distribution assumed. The endpoint is necessary if attainable.
This is an iff over all allowable corrections to the count alone. -/
theorem robust (gap planned lo hi : ℤ) (valid : lo ≤ hi) :
    (∀ d, lo ≤ d → d ≤ hi → gap < 2 * (gap - planned - d)) ↔
    2 * hi < gap - 2 * planned := by
  constructor
  · intro h
    have t := h hi valid (by omega)
    omega
  · intro h d h1 h2
    omega

/-- Without an independent stock count any residual can be relabelled.
Accounting alone cannot choose a split. -/
theorem unidentified (gap planned draw missed : ℤ) (same : gap = planned + draw + missed)
    (target : ℤ) : ∃ d, gap = planned + d + target := by
  exact ⟨draw + missed - target, by omega⟩

end ResearchLab.Adjustment
