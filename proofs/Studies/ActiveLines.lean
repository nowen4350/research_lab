import ResearchLab.Economics.SpatialCost
import Mathlib.Tactic.NormNum

/-! A production comparison, January to October 2026. For the point
calculation multiply all counts by three to keep the US proxy integral. -/
namespace Studies.ActiveLines
open ResearchLab.SpatialCost

/-- The US annualized series has sum 106.7617 million, divided by twelve.
The two residuals assume the three issuers fit inside each aggregate. -/
theorem threshold (w : ℝ) :
    exposed (3*2570081) (26690425-3*2570081) w <
      exposed (3*1693530) (3*26412000-3*1693530) w ↔
    (2629653:ℝ)/55175228 < w := by
  rw [coverage_iff (by norm_num)]
  norm_num

end Studies.ActiveLines
