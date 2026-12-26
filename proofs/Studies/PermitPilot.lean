import Mathlib.Tactic.NormNum

/-! X contrast in the original December 2022 archive. The nine inputs
are leader and total watts before, then leader and total watts after.
The exact rational comparisons apply to the frozen assignments only. -/
namespace Studies.PermitPilot

def change (u a v b : ℚ) := v/b - u/a
def gap (x y z : ℚ) := x - (y+z)/2

def hill : ℚ :=
  gap (change 173372 893533 393264 1062330)
      (change 133859 839743 126757 725909)
      (change 102150 284655 7524 92500)

def menifee : ℚ :=
  gap (change 4260888 6855104 5610370 9823655)
      (change 1449265 3836653 2472261 6058545)
      (change 1888926 3201515 1719960 4413288)

def stockton : ℚ :=
  gap (change 3609489 10399089 4920878 12337691)
      (change 2352796 5066716 3704478 6421705)
      (change 688073 1147172 1162364 1690685)

def equal := (hill + menifee + stockton)/3
def weighted (w : ℚ) :=
  (w*hill + 6855104*menifee + 10399089*stockton)/(w+6855104+10399089)

theorem primary :
    0 < hill ∧ 0 < menifee ∧ stockton < 0 ∧
    9782/100000 < equal ∧ equal < 9783/100000 := by
  norm_num [equal,hill,menifee,stockton,gap,change]

/-- This substitution changes the estimand. It keeps peer weights fixed. -/
theorem pre_watts :
    46/100000 < weighted 893533 ∧ weighted 893533 < 47/100000 ∧
    weighted 893533 * 200 < equal ∧ weighted 860000 < 0 ∧
    menifee + stockton < 0 := by
  norm_num [weighted,equal,hill,menifee,stockton,gap,change]

theorem mixed :
    change 4260888 6855104 5610370 9823655 < 0 ∧
    change 4260888 6855104 5610370 9823655 < change 1449265 3836653 2472261 6058545 ∧
    change 1888926 3201515 1719960 4413288 < change 4260888 6855104 5610370 9823655 := by
  norm_num [change]

end Studies.PermitPilot
