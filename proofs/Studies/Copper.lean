import ResearchLab.Economics.CapitalInputs

namespace Studies.Copper

open ResearchLab.CapitalInputs

def comparison : List (String × List Nat) :=
  [("china",[1800000,5359000,13410000,14000000,14720000]),
   ("overlap",[1096000,282000,211200,204275]),
   ("us",[180,1640000,889000,37540,453000,332817,18,2055]),
   ("turnover",[800000,600000,775000]),
   ("stock",[37810,37540,84700,453000,123000,491000])]

/-- All imports and exports of refined copper cease. Demand, refinery rate and
available on-site stocks stay fixed. Rate is in whole tonnes per day. -/
def canFill (wait metal rate : ℕ) : Prop :=
  supplied 180 (1640000-889000) (37540*365) wait (metal*365) (rate*365)

theorem threshold (wait metal rate : ℕ) (h : wait ≤ 180) :
    canFill wait metal rate ↔
      wait ≤ 18 ∧ 332817 ≤ metal ∧ 332817 ≤ (180-wait)*rate := by
  rw [canFill,two_dates _ _ _ _ _ _ h, ← Nat.mul_assoc]
  omega

theorem last_day (metal rate : ℕ) :
    canFill 18 metal rate ↔ 332817 ≤ metal ∧ 2055 ≤ rate := by
  rw [threshold _ _ _ (by decide)]
  omega

theorem stock_growth :
    37540 < (37810:ℕ) ∧ 491000-123000 ≤ (453000:ℕ)-84700 := by decide

/-- A rounding exercise, conditional on a common mass definition. -/
theorem calendar (r old inside : ℕ) (retained : 445*(1096000-1000) ≤ r*1000)
    (earlier : old ≤ 282000+1000) (fits : r ≤ old+inside) :
    204275 ≤ inside := by
  have := overlap fits
  omega

theorem gaps (primary secondary other : ℕ) (m : primary ≤ 1800000)
    (s : secondary ≤ 5359000) :
    (13410000 ≤ primary + secondary + other → 6251000 ≤ other) ∧
    (14000000 ≤ primary + secondary + other → 6841000 ≤ other) ∧
    (14720000 ≤ primary + secondary + other → 7561000 ≤ other) := by omega

theorem majority (primary secondary other : ℕ) (m : primary ≤ 1800000)
    (s : secondary + 204275 ≤ 5359000) (flow : 14000000 ≤ primary+secondary+other) :
    14000000 < 2 * other := by
  have := feed_floor flow m s
  omega

theorem retirement (old recycled fresh : ℕ) (rate : recycled ≤ old)
    (need : 800000 ≤ recycled + fresh) :
    (4 * old ≤ 800000 → 600000 ≤ fresh) ∧ (32 * old ≤ 800000 → 775000 ≤ fresh) := by
  constructor <;> intro h <;> have := replacement h rate need <;> omega

end Studies.Copper
