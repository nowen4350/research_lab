import ResearchLab.Decision.ExerciseBound
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

namespace Studies.PutRatio

open ResearchLab.Decision.Exercise

noncomputable section

/-- The reciprocal-price condition is an extra hypothesis, separate from
the discounted spot price equality. All amounts are in a single cash unit. -/
structure Allowed (m : Model ℝ) : Prop where
  payoff : ∀ s, m.payoff s = max (100 - s) 0
  prices : ∀ s, 0 < s → 0 < m.up s ∧ 0 < m.down s
  mean : ∀ s, 0 < s → step m s (m.up s) (m.down s) = s
  drift : ∀ s, 0 < s → step m s (1/m.up s) (1/m.down s) ≤ 1/s

theorem cap (m : Model ℝ) (hm : Allowed m) (n : ℕ) (π : Strategy n)
    (s : ℝ) (hs : 0 < s) : expected m π s ≤ 2500 / s := by
  apply envelope m (fun x => 0 < x) (fun x => 2500 / x) hm.prices _ _ n π s hs
  · intro x hx
    change 0 < x at hx
    rw [hm.payoff]
    refine max_le ((le_div_iff₀ hx).mpr ?_) (by positivity)
    nlinarith [sq_nonneg (x - 50)]
  · intro x hx
    calc
      step m x (2500 / m.up x) (2500 / m.down x) =
          2500 * step m x (1 / m.up x) (1 / m.down x) := by unfold step; ring
      _ ≤ 2500 * (1/x) := mul_le_mul_of_nonneg_left (hm.drift x hx) (by norm_num)
      _ = 2500 / x := by ring

theorem guarantee (m : Model ℝ) (hm : Allowed m) (n : ℕ) (π : Strategy n) :
    24/25 * expected m π 60 ≤ expected m (.exercise : Strategy n) 60 := by
  have H := cap m hm n π 60 (by norm_num)
  rw [expected, hm.payoff]
  norm_num
  linarith

/-- Rare upside preserves the discounted mean. The down price is exactly
50 when starting at 60. -/
def family (p : ℝ) (hp : 0 < p ∧ p < 1) : Model ℝ where
  payoff s := max (100-s) 0
  up s := (5/6 + 11/30 / p) * s
  down s := 5/6 * s
  q _ := p
  prob _ := ⟨hp.1.le,hp.2.le⟩
  discount := 5/6
  positive := by norm_num

theorem member (p : ℝ) (hp : 0 < p ∧ p < 1) : Allowed (family p hp) := by
  have hp0 := hp.1
  constructor
  · intro s; rfl
  · intro s hs
    simp only [family]
    constructor <;> positivity
  · intro s _
    simp only [family,step]
    field_simp
    ring
  · intro s hs
    have h : 0 < (5:ℝ)/6 * s := by positivity
    have d : 5/6 * s ≤ (5/6 + 11/30/p)*s := by
      apply mul_le_mul_of_nonneg_right _ hs.le
      exact le_add_of_nonneg_right (by positivity)
    simp only [family,step]
    have hx := mul_le_mul_of_nonneg_left (one_div_le_one_div_of_le h d) hp0.le
    apply le_trans (mul_le_mul_of_nonneg_left (add_le_add_left hx _) (by norm_num : (0:ℝ) ≤ 5/6))
    field_simp
    nlinarith

def waitOne : Strategy 1 := .wait .exercise .exercise

theorem wait_value (p : ℝ) (hp : 0 < p ∧ p < 1) (small : p ≤ 11/25) :
    expected (family p hp) waitOne 60 = 125/3 * (1-p) := by
  have h : 100 - (5/6 + 11/30/p)*60 ≤ 0 := by
    have a : (5:ℝ)/6 ≤ 11/30 / p := (le_div_iff₀ hp.1).mpr (by linarith)
    linarith
  simp only [waitOne,expected,step,family, max_eq_right h]
  norm_num
  ring

/-- No strictly larger uniform factor works, already at one period. -/
theorem sharp (t : ℝ) (ht : 24/25 < t) :
    ∃ m : Model ℝ, Allowed m ∧
      expected m (.exercise : Strategy 1) 60 < t * expected m waitOne 60 := by
  let p := (t-24/25)/(3*t)
  have dt : 0 < 3*t := by linarith
  have hp : 0 < p ∧ p < 1 := ⟨div_pos (by linarith) dt,
    (div_lt_iff₀ dt).mpr (by linarith)⟩
  have small : p ≤ 11/25 := (div_le_iff₀ dt).mpr (by linarith)
  refine ⟨family p hp, member p hp, ?_⟩
  rw [wait_value p hp small, expected]
  have eq : p * (3*t) = t-24/25 := div_mul_cancel₀ _ dt.ne'
  norm_num [family]
  nlinarith

/-- Mean pricing alone does not imply a 95% guarantee. -/
def exception : Model ℝ where
  payoff s := max (100-s) 0
  up s := (13/6)*s
  down s := (1/18)*s
  q _ := 1/2
  prob _ := by norm_num
  discount := 9/10
  positive := by norm_num

theorem fails_without_drift :
    (∀ s, step exception s (exception.up s) (exception.down s) = s) ∧
    ¬ Allowed exception ∧ expected exception waitOne 60 = 87/2 ∧
    expected exception (.exercise : Strategy 1) 60 < 19/20 * expected exception waitOne 60 := by
  refine ⟨fun s => ?_, ?_, ?_, ?_⟩
  · norm_num [step,exception]
    ring
  · intro h
    have bad := h.drift 60 (by norm_num)
    norm_num [step,exception] at bad
  · norm_num [waitOne,expected,step,exception]
  · norm_num [waitOne,expected,step,exception]

end

end Studies.PutRatio
