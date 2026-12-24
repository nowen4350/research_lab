import ResearchLab.Economics.DeliveryWindow

namespace Studies.DeliveryWindow

open ResearchLab.Flow ResearchLab.Capital ResearchLab.DeliveryWindow

/-- Fourteen units arrive together at the start of the given week. -/
def batch (week t : Nat) : Nat := if t = week then 14 else 0

/-- Seven slots a week for four weeks. One week can be lost. -/
def slots (lost t : Nat) : Nat := if t = lost then 0 else 7

/-- Units accepted by the end of week four. The budget is 140 and each unit costs 10. -/
def output (release part lost fee : Nat) : Nat :=
  accepted (batch release) (batch part) (slots lost) 4 ((140 - fee) / 10)

/-- The cap in the example is the funding test used elsewhere in the lab. -/
theorem funded (fee q : Nat) : affordable 140 fee 10 q ↔ q ≤ (140 - fee) / 10 := by
  unfold affordable
  omega

/-- Order: old plan, fee cut, earlier release, both. Week 9 means no loss. -/
def row (part lost : Nat) : List Nat :=
  [output 2 part lost 40, output 2 part lost 0, output 1 part lost 40, output 1 part lost 0]

theorem normal : row 1 9 = [10, 14, 10, 14] := by decide

/-- Two interruptions cut the old plan to the same seven units. Earlier release
recovers three in the first and none in the second. -/
theorem same_loss :
    row 1 3 = [7, 7, 10, 14] ∧ row 3 9 = [7, 7, 7, 7] := by decide

/-- The week opened by the earlier release is lost instead. -/
theorem window_lost : row 1 1 = [10, 14, 10, 14] := by decide

end Studies.DeliveryWindow
