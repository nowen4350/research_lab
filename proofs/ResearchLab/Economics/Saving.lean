import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-! A comparison of investment and services with liquid terminal wealth.
All dates including the terminal date count. Total log weight is one.
s is the surviving fraction of active capacity, g new units per invested
unit and d the weight put on the continuation. A unit of ordinary service
uses that unit of capacity for the period. No negative gross investment. -/

namespace ResearchLab.Saving
open Real

def allowed (s g : ℝ) (k c : ℕ → ℝ) (t : ℕ) : Prop :=
  0 < c t ∧ c t ≤ k t ∧ 0 < k (t+1) ∧
  k (t+1) + g * c t ≤ (s+g)*k t

noncomputable def score (d : ℝ) (k c : ℕ → ℝ) (t : ℕ) : ℕ → ℝ
  | 0 => log (k t)
  | n+1 => (1-d) * log (c t) + d * score d k c (t+1) n

noncomputable def bonus (d m : ℝ) : ℕ → ℝ
  | 0 => 0
  | n+1 => m + d * bonus d m n

noncomputable def premium (d f w : ℝ) := (1-d) * log f + d * log w

/-- Slackness at the service limit. f is today's consumption fraction,
w the stock growth factor. -/
def plan (s g d f w : ℝ) : Prop :=
  0 < f ∧ f ≤ 1 ∧ 0 < w ∧ w + g*f = s+g ∧
  0 ≤ (1-d)/f - d/w*g ∧ ((1-d)/f - d/w*g) * (1-f) = 0

theorem interior {s g d : ℝ} (hs : 0 ≤ s) (hg : 0 < g) (hd : 0 < d)
    (h : d < 1) (save : s ≤ d*(s+g)) :
    plan s g d ((1-d)*(s+g)/g) (d*(s+g)) := by
  have a : 0 < 1-d := by linarith
  have pos : 0 < s+g := by linarith
  have eq : (1-d)/((1-d)*(s+g)/g) - d/(d*(s+g))*g = 0 := by
    field_simp
    ring
  refine ⟨by positivity,?_,by positivity,?_,eq.ge,by rw [eq,zero_mul]⟩
  · rw [div_le_iff₀ hg]
    linarith
  · field_simp
    ring

theorem no_new {s g d : ℝ} (hs : 0 < s) (wait : d*(s+g) ≤ s) :
    plan s g d 1 s := by
  refine ⟨by norm_num,le_rfl,hs,by ring,?_,by ring⟩
  simp only [div_one,sub_nonneg,div_mul_eq_mul_div]
  rw [div_le_iff₀ hs]
  linarith

theorem log_line {x y : ℝ} (hx : 0 < x) (hy : 0 < y) :
    log x - log y ≤ (x-y)/y := by
  rw [← log_div hx.ne' hy.ne',sub_div,div_self hy.ne']
  exact log_le_sub_one_of_pos (div_pos hx hy)

theorem unit_bound {s g d f w x y : ℝ} (hd : 0 < d) (h : d < 1)
    (best : plan s g d f w) (hx : 0 < x) (cap : x ≤ 1) (hy : 0 < y)
    (resources : y + g*x ≤ s+g) :
    premium d x y ≤ premium d f w := by
  obtain ⟨hf,_,hw,use,shadow,slack⟩ := best
  have pay : 0 < d/w := div_pos hd hw
  have cost : y-w ≤ -(g*(x-f)) := by linarith
  have a := mul_le_mul_of_nonneg_left cost pay.le
  have b := mul_nonneg shadow (sub_nonneg.mpr cap)
  have v := mul_le_mul_of_nonneg_left (log_line hx hf) (sub_nonneg.mpr h.le)
  have z := mul_le_mul_of_nonneg_left (log_line hy hw) hd.le
  rw [← mul_div_assoc,mul_div_right_comm] at v z
  unfold premium
  linarith only [a,b,slack,v,z]

theorem optimal {s g d f w : ℝ} (hd : 0 < d) (h : d < 1)
    (best : plan s g d f w) (k c : ℕ → ℝ) (n t : ℕ)
    (path : ∀ i, t ≤ i → i < t+n → allowed s g k c i) :
    score d k c t n ≤ log (k t) + bonus d (premium d f w) n := by
  induction n generalizing t with
  | zero => simp [score,bonus]
  | succ n ih =>
    obtain ⟨hc,hk,hk',res⟩ := path t le_rfl (by omega)
    have kp := hc.trans_le hk
    have cap := (div_le_one kp).2 hk
    have ratio : k (t+1)/k t + g*(c t/k t) ≤ s+g := by
      rw [← mul_div_assoc,← add_div,div_le_iff₀ kp]
      exact res
    have this := unit_bound hd h best (div_pos hc kp) cap (div_pos hk' kp) ratio
    unfold premium at this
    rw [log_div hc.ne' kp.ne',log_div hk'.ne' kp.ne'] at this
    have tail := ih (t+1) (fun i a b => path i (by omega) (by omega))
    rw [score,bonus]
    unfold premium at *
    linarith only [this,mul_le_mul_of_nonneg_left tail hd.le]

theorem attained {s g d f w : ℝ} (best : plan s g d f w)
    (k c : ℕ → ℝ) (hk : ∀ i, 0 < k i) (consume : ∀ i, c i = f*k i)
    (grow : ∀ i, k (i+1) = w*k i) (n t : ℕ) :
    allowed s g k c t ∧ score d k c t n = log (k t) + bonus d (premium d f w) n := by
  obtain ⟨hf,hf1,hw,use,_⟩ := best
  constructor
  · refine ⟨by rw [consume]; exact mul_pos hf (hk _),?_,hk _,?_⟩
    · rw [consume]
      exact mul_le_of_le_one_left (hk _).le hf1
    · rw [grow,consume,← mul_assoc,← add_mul,use]
  induction n generalizing t with
  | zero => simp [score,bonus]
  | succ n ih =>
    rw [score,bonus,ih (t+1),consume,grow,
      log_mul hf.ne' (hk _).ne',log_mul hw.ne' (hk _).ne']
    unfold premium
    ring

end ResearchLab.Saving
