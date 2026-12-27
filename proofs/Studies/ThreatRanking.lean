import ResearchLab.Economics.Sorting
import Mathlib.Tactic.NormNum

/-! The triples are rows, scored rows, direct concessions. The reader compares
the inputs with the published aggregates. The coding of threats is empirical. -/
namespace Studies.ThreatRanking
open ResearchLab.Sorting

theorem same {p : ℝ} (n k : ℝ) : loss n k p - loss n k p = 0 := by ring

/-- The only cell with variation has one concession in three lower-ranked threats,
and none in two higher-ranked ones. The forecasts in every other cell coincide. -/
theorem adverse {p q : ℝ} (inc : p < q) :
    loss 5 1 ((3*p+2*q)/5) < loss 3 1 p + loss 2 0 q := by
  have s := identity (l := 3) (h := 2) (by norm_num) 1 0 p q
  norm_num at s
  apply sub_neg.mp
  rw [s]
  exact reversed (by norm_num) (by norm_num) (sub_pos.mpr inc) (by norm_num)

theorem from_US :
    let g := change 3 2 1 0 (76551737 / 460216575)
    (-8314/1000000 < g/20 ∧ g/20 < -8313/1000000) ∧
    (-4619/1000000 < g/36 ∧ g/36 < -4618/1000000) := by
  norm_num [change]

/-- In this separate trade population x,y,z count *all* successes in the
low-forecast part of each incomplete cell. 56 rows have no split. -/
noncomputable def trade (x y z t : ℝ) :=
  (change 4 2 4 1 (t*(1/13)) +
   change 31 1 x 1 (t*(38354931/1260169625)) +
   change 82 1 y 1 (t*(8401037/66320100)) +
   change 131 2 z 2 (t*(29728559261/116135179875))) / 310

theorem trade_range {x y z : ℝ} (hx : 5 ≤ x ∧ x ≤ 21)
    (hy : 8 ≤ y ∧ y ≤ 62) (hz : 14 ≤ z ∧ z ≤ 62) :
    1145/1000000 < trade x y z 1 ∧ trade x y z 1 < 2968/1000000 := by
  unfold trade change
  constructor <;> linarith

/-- Even an arbitrary common partial shrinkage towards the matched forecasts
retains a strictly positive gain for every completion of the missing outcomes. -/
theorem partial_gain {x y z t : ℝ} (hx : 5 ≤ x ∧ x ≤ 21)
    (hy : 8 ≤ y ∧ y ≤ 62) (hz : 14 ≤ z ∧ z ≤ 62) (ht : 0 < t) (ht' : t ≤ 1) :
    t * (1145/1000000) < trade x y z t := by
  have e := mul_lt_mul_of_pos_left (trade_range hx hy hz).1 ht
  refine e.trans_le ?_
  unfold trade
  rw [← mul_div_assoc, mul_add, mul_add, mul_add]
  simp only [one_mul]
  exact div_le_div_of_nonneg_right
    (add_le_add (add_le_add (add_le_add
      (shrink (by norm_num) (by norm_num) ht.le ht' _ _ _)
      (shrink (by norm_num) (by norm_num) ht.le ht' _ _ _))
      (shrink (by norm_num) (by norm_num) ht.le ht' _ _ _))
      (shrink (by norm_num) (by norm_num) ht.le ht' _ _ _)) (by norm_num)

def comparison : List (String × List Nat) := [
    ("trade0", [4, 4, 4, 2, 2, 1, 1, 13]),
    ("trade1", [31, 15, 5, 1, 1, 1, 38354931, 1260169625]),
    ("trade2", [82, 28, 8, 1, 1, 1, 8401037, 66320100]),
    ("trade3", [131, 83, 14, 2, 2, 2, 29728559261, 116135179875]),
    ("toUS", [20, 20, 1, 0, 0, 0]),
    ("fromUS", [20, 14, 2, 3, 3, 1, 2, 2, 0, 76551737, 460216575]),
    ("worldTrade", [310, 166, 43, 6, 6, 5, 1145, 2968]),
    ("targetLoss", [4619, 4618]),
    ("bilateralLoss", [8314, 8313])]
end Studies.ThreatRanking
