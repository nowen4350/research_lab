import ResearchLab.Economics.WarningTest

/-! After the country-code repair at fixed design. 14 mine products, two fuels, four ores. The candidates and test rows
    stay frozen even if missing quantities later turn up. Cells are ordered
    by the indicator for a prior 20 percent decline, then prior conflict. -/

namespace Studies.AdjustedWarnings

open ResearchLab.WarningTest

def training : List Counts :=
  [(5185,827,71),(1392,232,16),(747,317,78),(214,83,19)]

def metals : List Counts :=
  [(2553,435,6),(735,142,3),(399,150,10),(122,38,4)]

def fuels : List Counts :=
  [(1186,94,2),(416,15,0),(86,45,1),(19,6,0)]

def ores : List Counts :=
  [(550,124,3),(204,68,2),(107,52,5),(69,23,1)]

def comparison : List (String × List Nat) :=
  [("training",training),("metals",metals),("fuels",fuels),("ores",ores)].map
    fun (name, cells) => (name, cells.flatMap fun (a,b,c) => [a,b,c])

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

end Studies.AdjustedWarnings
