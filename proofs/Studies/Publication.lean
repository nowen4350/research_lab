import ResearchLab.Economics.RateComparison
import ResearchLab.Economics.CountTail

namespace Studies.Publication

open ResearchLab.CountTail

/-- Four creators. The event is at least two distinct positive decisions.
    This is a bound on forecasts over counts, not a sampling confidence level. -/
theorem two (m p : ℝ) :
    Attains 4 1 m p ↔ 0 ≤ p ∧ p ≤ 1 ∧ 2*p ≤ m ∧ m ≤ 1 + 3*p := by
  rw [sharp (by decide : 1 < 4)]
  norm_num
  intro _ _ _
  constructor <;> intro <;> linarith

/-- A belief that the average chance per publisher is 60 percent gives
    no definite answer to which side of one half the group event falls on. -/
theorem sixty (p : ℝ) :
    Attains 4 1 (4 * (3/5)) p ↔ 7/15 ≤ p ∧ p ≤ 1 := by
  rw [two]
  constructor
  · rintro ⟨_,h,_,a⟩
    exact ⟨by linarith,h⟩
  · rintro ⟨a,b⟩
    exact ⟨by linarith,b,by linarith,by linarith⟩

/-- If only the average over the four marginal chances is known,
    a strict majority probability is forced exactly above five eighths. -/
theorem more_likely (a : ℝ) (lo : 0 ≤ a) (hi : a ≤ 1) :
    (∀ p, Attains 4 1 (4*a) p → 1/2 < p) ↔ 5/8 < a := by
  constructor
  · intro all
    by_contra! h
    by_cases small : 4*a ≤ 1
    · have atZero := all 0 ((two ..).mpr ⟨by norm_num,by norm_num,by linarith,by linarith⟩)
      linarith
    · have atLow := all ((4*a-1)/3) ((two ..).mpr
        ⟨by linarith,by linarith,by linarith,by linarith⟩)
      linarith
  · intro h p hp
    have bound := ((two ..).mp hp).2.2.2
    linarith

/-- The separate-text fraction changed under the fixed screen.
    Probabilities of unrestricted downstream use are not observed. -/
theorem paired_share : 40 * 96 < 44 * 119 := by decide

/-- Allow a fraction of the 36 and 47 tag-only cases to count under
    a broader definition. Solve for the gap between completion rates. -/
theorem continuous (d : ℝ) (lo : 0 ≤ d) (hi : d ≤ 1) :
    ResearchLab.RateComparison.Possible (44/96) (36/96) (40/119) (47/119) d ↔
      292/1071 ≤ d := by
  rw [ResearchLab.RateComparison.larger _ _ (by norm_num) (by norm_num) lo hi]
  constructor <;> intro h <;> linarith

/-- For actual whole listings the minimum gap is 470/(36*47) = 5/18.
    Inputs x and y are additional favorable outcomes, not assumptions
    that a particular software license grants commercial rights. -/
theorem whole (x y : ℕ) (hx : x ≤ 36) (hy : y ≤ 47)
    (catchUp : (44+x)*119 ≤ (40+y)*96) :
    47*x + 470 ≤ 36*y := by
  by_cases h : x ≤ 22
  · omega
  have cases : x = 23 ∨ x = 24 ∨ x = 25 ∨ x = 26 := by omega
  rcases cases with h | h | h | h <;> omega

theorem attained : (44+26)*119 ≤ (40+47)*96 ∧ 47*26+470 = 36*47 ∧
    470*18 = 5*(36*47) := by decide

end Studies.Publication
