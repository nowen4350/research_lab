import ResearchLab.Economics.PanelEvidence

namespace Studies.ShopFloor
open ResearchLab.PanelEvidence

/-- Hundredths of percentage points, and products before division by 10000. -/
def comparison : List (String × List Nat) := [
    ("yes", [220, 340, 230, 1280, 340, 790, 490, 470]),
    ("unclear", [570, 690, 620, 2670]),
    ("plan", [1740, 2450, 5900, 4263000, 10266000]),
    ("price", [6030, 810, 4884300]),
    ("reports", [3420, 550, 1060, 790, 2670])]

def entry (r c : Nat) : Nat := ((comparison[r]?.map Prod.snd).getD [])[c]?.getD 0

/-- Production, sourcing, quality and sales. Even rounding each affirmative
share outward by half a tenth leaves 470 basis points. -/
theorem audit :
    max (entry 0 0) (max (entry 0 1) (entry 0 2)) = entry 0 4 ∧
    entry 0 0 + entry 0 1 + entry 0 2 = entry 0 5 ∧
    entry 0 3 = entry 0 5 + entry 0 6 ∧ entry 0 6 = entry 0 7 + 20 ∧
    entry 0 5 + entry 1 0 + entry 1 1 + entry 1 2 = entry 1 3 ∧
    entry 0 5 = entry 4 3 ∧ entry 1 3 = entry 4 4 := by decide

theorem floor {u i j k ij ik jk ijk s : ℝ}
    (h : Cells 10000 220 340 230 u i j k ij ik jk ijk)
    (both : s ≤ u) :
    340 ≤ u ∧ u ≤ 790 ∧ 0 ≤ ijk ∧ ijk ≤ 220 ∧ 490 ≤ 1280-s := by
  have b := union_bounds h
  norm_num at b
  obtain ⟨a,c,d,e⟩ := b
  exact ⟨a,c,d,e,by linarith⟩

/-- Smallest union by nesting, largest by disjoint assignment.
Intermediate distributions interpolate while keeping the marginals. -/
theorem every {t : ℝ} (lo : 0 ≤ t) (hi : t ≤ 1) :
    Cells 10000 220 340 230 (790-450*t)
      (220*(1-t)) (340-230*t) (230*(1-t)) 0 0 (10*t) (220*t) := by
  unfold Cells
  repeat' first | constructor | linarith

/-- Multiplication assumes the scoped planning question is correctly
aligned with the corresponding marginal on all manufacturers. -/
theorem planning :
    entry 2 0 * entry 2 1 = entry 2 3 ∧ entry 2 0 * entry 2 2 = entry 2 4 ∧
    entry 3 0 * entry 3 1 = entry 3 2 ∧ entry 3 2 = 4884300 ∧
    entry 2 3 < entry 0 5 * 10000 ∧ entry 0 5 * 10000 < entry 2 4 := by decide

/-- With only respondents citing cost eligible, any converted share r
of them is possible, including zero. -/
theorem price {r : ℝ} (lo : 0 ≤ r) (hi : r ≤ 1) :
    0 ≤ 6030*810*r ∧ 6030*810*r ≤ 4884300 := by
  constructor <;> linarith

/-- t denotes the surviving fraction after aligning the source coverage
and application definition. No such alignment is observed here. -/
theorem bridge (t : ℝ) :
    (790 < 3420*t ↔ 79/342 < t) ∧
    (2670 < 3420*t ↔ 89/114 < t) ∧
    (790 < 1060*t ↔ 79/106 < t) ∧
    (t ≤ 1 → 1060*t < 2670) := by
  repeat' first | constructor | (intro h; linarith)

end Studies.ShopFloor
