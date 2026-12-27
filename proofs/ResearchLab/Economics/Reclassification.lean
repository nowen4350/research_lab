import Mathlib.Data.Nat.Basic

/-! Two reports on a flow of whole items, each split across two categories.
A common item occupies one slot in each report. Budget r counts the common
items for which the reports can disagree on the category. -/

namespace ResearchLab.Reclassification

/-- Counts x and y agree on category. Counts p and q switch in opposite directions. -/
def fits (a b c d r x y p q : ℕ) : Prop :=
  x + p ≤ a ∧ y + q ≤ b ∧ x + q ≤ c ∧ y + p ≤ d ∧ p + q ≤ r

def upper (a b c d r : ℕ) : ℕ := min (min (a + b) (c + d)) (min a c + min b d + r)

theorem limit (a b c d r x y p q : ℕ) (h : fits a b c d r x y p q) :
    x + y + p + q ≤ upper a b c d r := by
  unfold fits at h
  unfold upper
  omega

/-- First pair everything that agrees. Any remaining opposite residuals
can be paired up to the available budget. -/
theorem sharp (a b c d r : ℕ) :
    ∃ x y p q, fits a b c d r x y p q ∧ x + y + p + q = upper a b c d r := by
  refine ⟨min a c, min b d, min r (min (a - c) (d - b)), min r (min (b - d) (c - a)), ?_⟩
  unfold fits upper
  omega

/-- A proposed minimum number of common units can be attained exactly
when each report contains enough and the category deficit fits the budget. -/
theorem possible (a b c d r target : ℕ) :
    (∃ x y p q, fits a b c d r x y p q ∧ target ≤ x + y + p + q) ↔
      target ≤ a+b ∧ target ≤ c+d ∧ target - (min a c + min b d) ≤ r := by
  constructor
  · rintro ⟨x, y, p, q, h, ht⟩
    have hle := limit _ _ _ _ _ _ _ _ _ h
    unfold upper at hle
    omega
  · intro h
    obtain ⟨x, y, p, q, hf, he⟩ := sharp a b c d r
    refine ⟨x, y, p, q, hf, ?_⟩
    unfold upper at he
    omega

end ResearchLab.Reclassification
