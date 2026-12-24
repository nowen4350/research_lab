import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Robust growth comparisons when billing location and customer location
can diverge. The errors in each period can include reassignment to or from
third regions. The worst endpoint is itself a two-region transfer. -/

namespace ResearchLab.Geography

/-- Sign of the growth difference, when both old denominators are positive.
L and R are the two locations, subscripts zero and one are periods. -/
def lead (l₀ r₀ l₁ r₁ : ℝ) : ℝ := l₁*r₀ - r₁*l₀

theorem difference (l₀ r₀ l₁ r₁ : ℝ) (hl : 0 < l₀) (hr : 0 < r₀) :
    0 < lead l₀ r₀ l₁ r₁ ↔ r₁/r₀-1 < l₁/l₀-1 := by
  rw [sub_lt_sub_iff_right, div_lt_div_iff₀ hr hl, lead, sub_pos]

/-- Move x from right to left at baseline, y from left to right at follow-up.
Products of the two errors cancel. -/
theorem move (l₀ r₀ l₁ r₁ x y : ℝ) :
    lead (l₀+x) (r₀-x) (l₁-y) (r₁+y) =
    lead l₀ r₀ l₁ r₁ - x*(l₁+r₁) - y*(l₀+r₀) := by
  unfold lead
  ring

/-- Each absolute error is at most the mass that could have moved in the
period. This outer bound includes partial reassignment across other regions. -/
def Within (l r allowed left right : ℝ) : Prop :=
  l - allowed ≤ left ∧ left ≤ l + allowed ∧
  r - allowed ≤ right ∧ right ≤ r + allowed

theorem worst {l₀ r₀ l₁ r₁ x y a b c d : ℝ}
    (base : Within l₀ r₀ x a b) (next : Within l₁ r₁ y c d)
    (hl : x < l₀) (hr : x < r₀) (hl' : y ≤ l₁) (hr' : y ≤ r₁) :
    lead (l₀+x) (r₀-x) (l₁-y) (r₁+y) ≤ lead a b c d := by
  rcases base with ⟨i,j,k,_⟩
  rcases next with ⟨u,_,v,w⟩
  apply sub_le_sub
  · exact mul_le_mul u k (by linarith) (by linarith)
  · exact mul_le_mul w j (by linarith) (by linarith)

/-- Strict comparison under all permitted assignments iff the difference
exceeds a weighted sum of the two error budgets. -/
theorem robust (l₀ r₀ l₁ r₁ x y : ℝ) (hx : 0 ≤ x) (hy : 0 ≤ y)
    (hl : x < l₀) (hr : x < r₀) (hl' : y ≤ l₁) (hr' : y ≤ r₁) :
    (∀ a b c d, Within l₀ r₀ x a b → Within l₁ r₁ y c d → d/b-1 < c/a-1) ↔
    x*(l₁+r₁) + y*(l₀+r₀) < lead l₀ r₀ l₁ r₁ := by
  have top : Within l₀ r₀ x (l₀+x) (r₀-x) :=
    ⟨by linarith, le_rfl, le_rfl, by linarith⟩
  have bottom : Within l₁ r₁ y (l₁-y) (r₁+y) :=
    ⟨le_rfl, by linarith, by linarith, le_rfl⟩
  constructor
  · intro all
    have h := (difference _ _ _ _ (by linarith : 0 < l₀+x) (by linarith : 0 < r₀-x)).mpr
      (all _ _ _ _ top bottom)
    rw [move] at h
    linarith
  · intro margin a b c d base next
    apply (difference a b c d (by linarith [base.1]) (by linarith [base.2.2.1])).mp
    refine lt_of_lt_of_le ?_ (worst base next hl hr hl' hr')
    rw [move]
    linarith

end ResearchLab.Geography
