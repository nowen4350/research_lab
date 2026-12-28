import ResearchLab.Economics.AgeProfile
import Mathlib.Tactic.NormNum

/-! Exhibit 3, January 2024. Growth floors are for successive shipments
in 2026–35. Covered counts are 2034 stock less all possible pre-2026
survivors. Upper bounds include rounding. Units are individual robots.
The input checker reconstructs these hypotheses from the display. -/
namespace Studies.Humanoids
open ResearchLab.AgeProfile

theorem base {extra : ℝ} (h : Fits (139 / 100) 2265000 3007500 extra) :
    140850 ≤ extra := by
  have bound := deficit (by norm_num) h
  norm_num at bound
  exact bound

theorem bear {extra : ℝ} (h : Fits (139 / 100) 1286000 1732500 extra) :
    55040 ≤ extra := by
  have bound := deficit (by norm_num) h
  norm_num at bound
  exact bound

theorem bull {extra : ℝ} (h : Fits (148 / 100) 10447000 14966500 extra) :
    495060 ≤ extra := by
  have bound := deficit (by norm_num) h
  norm_num at bound
  exact bound

theorem blue {extra : ℝ} (h : Fits (149 / 100) 18627000 26923500 extra) :
    830730 ≤ extra := by
  have bound := deficit (by norm_num) h
  norm_num at bound
  exact bound

end Studies.Humanoids
