import ResearchLab.Economics.WarningTest

/-! 14 mine products, two fuels, four ores. The candidates and test rows
    stay frozen even if missing quantities later turn up. Cells are ordered
    by the indicator for a prior 20 percent decline, then prior conflict. -/

namespace Studies.ResourceWarnings

open ResearchLab.WarningTest

def training : List Counts :=
  [(5184,825,70),(1389,231,17),(746,316,78),(212,83,19)]

def metals : List Counts :=
  [(2539,431,7),(714,141,4),(395,150,10),(122,38,4)]

def fuels : List Counts :=
  [(1174,92,2),(408,17,0),(84,43,1),(21,8,0)]

def ores : List Counts :=
  [(550,124,3),(204,68,2),(107,52,5),(69,23,1)]

set_option maxRecDepth 8000
set_option maxHeartbeats 2500000

theorem observed :
    0 < total known (applyModel training metals) ∧
    total known (applyModel training fuels) < 0 ∧
    0 < total known (applyModel training ores) := by
  decide +kernel

theorem missing_metals (v : ℚ) (h : Attains (applyModel training metals) v) : 0 < v :=
  (always_better _).mpr (by decide +kernel) v h

theorem missing_fuels (v : ℚ) (h : Attains (applyModel training fuels) v) : v < 0 :=
  (always_worse _).mpr (by decide +kernel) v h

theorem missing_ores (v : ℚ) (h : Attains (applyModel training ores) v) : 0 < v :=
  (always_better _).mpr (by decide +kernel) v h

end Studies.ResourceWarnings
