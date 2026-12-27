import Mathlib.Data.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-! Score the ability to sort binary events separately from changing the forecast level.
The comparator keeps the mean of the two forecasts on the full cell, including missing
outcomes. All gains are reductions in the sum of squared errors. -/

namespace ResearchLab.Sorting

noncomputable section

def loss (n a p : ℝ) := a * (1 - p) ^ 2 + (n - a) * p ^ 2

/-- Counts l,h, positive counts a,b and the probability difference d. -/
def change (l h a b d : ℝ) := d * (2 * (l*b - h*a) - d*l*h) / (l+h)

theorem identity {l h : ℝ} (size : 0 < l+h) (a b p q : ℝ) :
    loss (l+h) (a+b) ((l*p+h*q)/(l+h)) - (loss l a p + loss h b q) =
      change l h a b (q-p) := by
  unfold change loss
  field_simp
  ring

theorem flat (l h a b : ℝ) : change l h a b 0 = 0 := by simp [change]

/-- Recalibrating levels cannot rescue an ordering opposite to the event rates. -/
theorem reversed {l h a b d : ℝ} (hl : 0 < l) (hh : 0 < h) (hd : 0 < d)
    (order : l*b ≤ h*a) : change l h a b d < 0 := by
  have hs : 2 * (l*b - h*a) - d*l*h < 0 := by
    have : 0 < d*l*h := by positivity
    linarith
  exact div_neg_of_neg_of_pos (mul_neg_of_pos_of_neg hd hs) (add_pos hl hh)

/-- The least favourable completion puts unknown successes in the lower group. -/
theorem lower {l h a b A B d : ℝ} (hl : 0 < l) (hh : 0 < h) (hd : 0 ≤ d)
    (ha : a ≤ A) (hb : B ≤ b) : change l h A B d ≤ change l h a b d := by
  exact div_le_div_of_nonneg_right
    (mul_le_mul_of_nonneg_left (by linarith only [mul_le_mul_of_nonneg_left hb hl.le, mul_le_mul_of_nonneg_left ha hh.le]) hd) (add_pos hl hh).le

/-- A common partial return to the pooled forecast preserves a positive gain. -/
theorem shrink {l h t : ℝ} (hl : 0 < l) (hh : 0 < h) (ht : 0 ≤ t) (ht' : t ≤ 1)
    (a b d : ℝ) : t * change l h a b d ≤ change l h a b (t*d) := by
  have ok : 0 ≤ t*(1-t)*d^2*l*h := by
    have : 0 ≤ 1-t := by linarith
    positivity
  unfold change
  rw [← mul_div_assoc]
  exact div_le_div_of_nonneg_right (by linarith only [ok]) (add_pos hl hh).le

end
end ResearchLab.Sorting
