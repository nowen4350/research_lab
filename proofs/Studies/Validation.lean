import ResearchLab.Incentives
import ResearchLab.Information.Binary
import Mathlib.Tactic.NormNum

namespace Studies.Validation

open ResearchLab.Information.Binary

/-- Cost 100 becomes 70 plus a software fee of 10. A bad order also
needs 40 of rework at a different desk. -/
theorem conflicting_costs : (70:ℝ) + 10 < 100 ∧ (100:ℝ) < 70 + 10 + 40 := by
  apply (ResearchLab.automation_gap _ _ _ _).mpr
  norm_num

/-- Green on 9/10 of good and 1/5 of bad orders, a 20 saving or 20 loss.
At all bad-order shares from 1/5 to 2/5 the robust cutoff is 8/5. -/
theorem paid (fee : ℝ) (h : 0 ≤ fee) :
    (∃ rule, ∀ p : ℝ, 1/5 ≤ p → p ≤ 2/5 →
      improves rule (branch p 18 4) (branch p 2 16) fee) ↔ fee < 8/5 := by
  rw [uniform_iff _ _ _ _ _ _ _ (by norm_num) (by norm_num) (by norm_num)
    (by norm_num) (by norm_num) h]
  norm_num [branch]
  constructor
  · rintro (⟨_, f⟩ | ⟨f, _⟩) <;> linarith
  · intro f
    exact Or.inl ⟨by linarith, by linarith⟩

/-- With no software fee, gains become 30 and losses 10. Even a free
warning cannot strictly beat both constants throughout the interval. -/
theorem waived (fee : ℝ) (h : 0 ≤ fee) :
    ¬ ∃ rule, ∀ p : ℝ, 1/5 ≤ p → p ≤ 2/5 →
      improves rule (branch p 27 2) (branch p 3 8) fee := by
  rw [uniform_iff _ _ _ _ _ _ _ (by norm_num) (by norm_num) (by norm_num)
    (by norm_num) (by norm_num) h]
  norm_num [branch]
  constructor <;> intro <;> linarith

end Studies.Validation
