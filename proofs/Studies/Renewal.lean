import ResearchLab.Economics.Renewals
import Mathlib.Data.Fintype.BigOperators
import Mathlib.Tactic.NormNum

namespace Studies.Renewal
open ResearchLab.Renewals

def thresholds (l h : ℝ) (j : Bool) : ℝ := if j then h else l

/-- Two equal accounts. A common posted price at the lower ceiling is
optimal exactly if its two margins cover the higher account's margin. -/
theorem keep_both (l h c : ℝ) (order : l < h) :
    Best Finset.univ (fun _ => 1) (thresholds l h) c l ↔ h-c ≤ 2*(l-c) := by
  simp only [Best, gross, units, Fintype.sum_bool, thresholds, if_true,
    Bool.false_eq_true, if_false, le_refl, if_pos order.le]
  constructor
  · intro all
    have test := all h
    simp only [le_refl, if_true, if_neg (not_le.mpr order)] at test
    linarith
  · intro prefer p
    split <;> split <;> linarith

theorem keep_one (l h c : ℝ) (order : l < h) (cost : c ≤ h) :
    Best Finset.univ (fun _ => 1) (thresholds l h) c h ↔ 2*(l-c) ≤ h-c := by
  simp only [Best, gross, units, Fintype.sum_bool, thresholds, if_true,
    Bool.false_eq_true, if_false, le_refl, if_neg (not_le.mpr order)]
  constructor
  · intro all
    have test := all l
    simp only [le_refl, if_true, if_pos order.le] at test
    linarith
  · intro prefer p
    split <;> split <;> linarith

/-- A reproducible account gets a cheaper alternative. Unit cost also
falls. A revenue-maximizing incumbent at zero new unit cost can raise the
quote while its optimized contribution still drops. -/
theorem higher_quote :
    Best Finset.univ (fun _ => 1) (thresholds 8 12) 1 8 ∧
    Best Finset.univ (fun _ => 1) (thresholds 2 12) 0 12 ∧
    gross Finset.univ (fun _ => 1) (thresholds 8 12) 1 8 = 14 ∧
    gross Finset.univ (fun _ => 1) (thresholds 2 12) 0 12 = 12 := by
  rw [keep_both _ _ _ (by norm_num), keep_one _ _ _ (by norm_num) (by norm_num)]
  simp only [gross, units, Fintype.sum_bool, thresholds]
  norm_num

/-- Saving on a fixed bill is a separate comparison. -/
theorem fixed_bill (old new : ℝ) : 12-new > 14-old ↔ 2 < old-new := by
  constructor <;> intro <;> linarith

/-- Expansion can hide any loss up to the starting amount in an idealized
cohort account when net retention reaches or exceeds 100 percent. -/
theorem net_only (starting ending lost : ℝ) (growth : starting ≤ ending) :
    (∃ kept expansion : ℝ, 0 ≤ kept ∧ 0 ≤ expansion ∧ 0 ≤ lost ∧
      kept + lost = starting ∧ kept + expansion = ending) ↔ 0 ≤ lost ∧ lost ≤ starting := by
  constructor
  · rintro ⟨_, _, _, _, h, _, _⟩
    exact ⟨h, by linarith⟩
  · rintro ⟨a,b⟩
    exact ⟨starting-lost, ending-starting+lost, by linarith, by linarith,
      a, by linarith, by linarith⟩

/-- Dollar change in annual recognized revenue, with each year's user
denominator an average of the opening and closing stocks. -/
theorem user_bridge (a b c r s : ℝ) :
    (b+c)/2 * s - (a+b)/2 * r =
      (c-a)/2 * r + (b+c)/2 * (s-r) := by ring

/-- Conditional outer bound from rounding end-user counts to the nearest
0.01 million. The shared middle endpoint cancels. -/
theorem volume_range (a b c : ℝ) (first : 18.115 ≤ a ∧ a ≤ 18.125)
    (last : 18.075 ≤ c ∧ c ≤ 18.085) :
    -0.025 ≤ (b+c)/2 - (a+b)/2 ∧ (b+c)/2 - (a+b)/2 ≤ -0.015 := by
  constructor <;> linarith [first.1, first.2, last.1, last.2]

end Studies.Renewal
