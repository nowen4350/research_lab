import ResearchLab.Economics.RealTerms
import Mathlib.Topology.Order.IntermediateValue
import Mathlib.Topology.Algebra.Ring.Real
import Mathlib.Tactic.FunProp

/-! Irreversible first release in a two-service exchange economy.
The second release arrives after the first. Waiting together does not
shorten that lag. Income uses the competitive price of the earlier model. -/
namespace ResearchLab.FirstMove
open RealTerms
noncomputable section

def lead (k s t q : ℝ) : ℝ :=
  (1-q)*(realIncome k s t - realIncome 1 s t) + q*(k-1)*realIncome 1 s t

def gate (r k q : ℝ) : ℝ :=
  q*k^2 + (2*q - (1-q)*r)*k + 1

/-- q is the normalized weight of the terminal tail. r measures the asymmetry
in claims on the first service and its complement. -/
theorem factor {k s t q : ℝ} (hk : 0 < k) (hs : 0 < s+t) :
    lead k s t q * (1+k)^2 =
      (k-1) * ((s+t)/2) * gate ((s-3*t)/(s+t)) k q := by
  unfold lead
  rw [change hk]
  unfold realIncome gate
  field_simp
  ring

theorem reluctant {k s t q : ℝ} (hk : 1 < k) (hs : 0 < s+t) :
    lead k s t q < 0 ↔ gate ((s-3*t)/(s+t)) k q < 0 := by
  have pos : 0 < k := by linarith
  have h : 0 < (k-1)*((s+t)/2) := mul_pos (sub_pos.mpr hk) (by positivity)
  have pos2 : 0 < (1+k)^2 := by positivity
  constructor
  · intro bad
    by_contra! good
    linarith only [factor (q:=q) pos hs,mul_nonneg h.le good,mul_neg_of_neg_of_pos bad pos2]
  · intro bad
    by_contra! good
    linarith only [factor (q:=q) pos hs,mul_nonneg good pos2.le,mul_neg_of_pos_of_neg h bad]

theorem square (r k q : ℝ) :
    4*(1+r)*gate r k q = (1-q)*(r*k-(r+2))^2 + (q*(r+2)^2-r^2)*(1+k)^2 := by
  unfold gate
  ring

/-- The whole interval of undesirable upgrades disappears exactly at
one threshold. A witness below the threshold is k = 1 + 2/r. -/
theorem refusal_band {r q : ℝ} (hr : 0 < r) (time : q ≤ 1) :
    (∃ k : ℝ, 1 < k ∧ gate r k q < 0) ↔ q*(r+2)^2 < r^2 := by
  have pos : 0 < 4*(1+r) := by positivity
  constructor
  · rintro ⟨k,_,h⟩
    by_contra! bad
    have a := mul_nonneg (sub_nonneg.mpr time) (sq_nonneg (r*k-(r+2)))
    have b := mul_nonneg (sub_nonneg.mpr bad) (sq_nonneg (1+k))
    linarith only [square r k q,a,b,mul_neg_of_pos_of_neg pos h]
  · intro h
    have hk : 1 < (r+2)/r := (lt_div_iff₀ hr).mpr (by linarith)
    refine ⟨(r+2)/r,hk,?_⟩
    by_contra! wrong
    have test := mul_nonneg pos.le wrong
    rw [square,mul_div_cancel₀ _ hr.ne',sub_self,zero_pow (by decide : 2 ≠ 0),mul_zero,zero_add] at test
    exact (not_lt_of_ge test) (mul_neg_of_neg_of_pos (sub_neg.mpr h) (by positivity))

/-- If partial release can use the present-income maximizing scale and
still start the same clock, the first party strictly prefers it to stasis. -/
theorem phased {k s t q : ℝ} (hk : 1 < k) (ht : 0 ≤ t)
    (hs : 2*t < s) (hq : 0 < q) (later : q ≤ 1) :
    0 < (1-q)*(realIncome (s/(s-2*t)) s t - realIncome 1 s t) +
      q*(k-1)*realIncome 1 s t := by
  have h := peak ht hs (by norm_num : (0:ℝ)<1)
  have a : 0 < s := by linarith
  have b : 0 < realIncome 1 s t := by unfold realIncome; positivity
  exact add_pos_of_nonneg_of_pos
    (mul_nonneg (sub_nonneg.mpr later) (sub_nonneg.mpr h))
    (mul_pos (mul_pos hq (sub_pos.mpr hk)) b)

/-- Payoffs relative to never starting. v when leading, w when following.
The opponent moves with probability p. Both movers trigger a fair lottery. -/
def start (v w p : ℝ) := v+p*(w-v)/2
def wait (w p d continuation : ℝ) := p*w+(1-p)*d*continuation
def bell (v w p d : ℝ) := (2*v+p*(w-v))*(1-d+d*p)-2*p*w

theorem indifferent (v w p d : ℝ) :
    start v w p = wait w p d (start v w p) ↔ bell v w p d = 0 := by
  unfold start wait bell
  constructor <;> intro h <;> linarith only [h]

/-- Waiting strictly dominates when leading is harmful and one can
always guarantee a nonnegative continuation relative to the old path. -/
theorem decline {v w p d z : ℝ} (bad : v < 0) (good : 0 ≤ w) (disc : 0 ≤ d)
    (prob : 0 ≤ p) (cap : p ≤ 1) (safe : 0 ≤ z) :
    start v w p < wait w p d z := by
  have h : (2-p)*v < 0 := mul_neg_of_pos_of_neg (by linarith) bad
  have rest := mul_nonneg (mul_nonneg (sub_nonneg.mpr cap) disc) safe
  unfold start wait
  linarith [mul_nonneg prob good]

/-- A positive first move beats a one-period delay against a passive
partner. Against a sure mover one prefers to follow. -/
theorem one_starts {v w d : ℝ} (ok : 0 < v) (adv : v < w) (disc : d < 1) :
    wait w 0 d v < start v w 0 ∧ start v w 1 < wait w 1 d w := by
  unfold wait start
  constructor <;> nlinarith

/-- A convex quadratic negative at 1 cannot have two distinct roots
between zero and one. Existence uses the opposite sign at zero. -/
theorem no_second_root {v w d x y : ℝ} (adv : v < w) (hd : 0 ≤ d)
    (xy : x < y) (limit : y < 1) (first : bell v w x d = 0) :
    bell v w y d < 0 := by
  have h : 0 ≤ d*(w-v)*(y-x)*(1-y) := by
    exact mul_nonneg (mul_nonneg (mul_nonneg hd (sub_nonneg.mpr adv.le))
      (sub_nonneg.mpr xy.le)) (sub_nonneg.mpr limit.le)
  have below := mul_neg_of_pos_of_neg (sub_pos.mpr xy) (sub_neg.mpr adv)
  have pos : 0 < 1-x := by linarith
  by_contra! wrong
  have top := mul_nonneg pos.le wrong
  have rem := mul_nonneg h pos.le
  have z := congrArg (fun t => (1-y)*t) first
  unfold bell at *
  linarith only [rem,below,z,top]

theorem mix {v w d : ℝ} (ok : 0 < v) (adv : v < w)
    (hd : 0 ≤ d) (disc : d < 1) :
    ∃! p : ℝ, 0 < p ∧ p < 1 ∧ bell v w p d = 0 := by
  have at0 : 0 < bell v w 0 d := by
    unfold bell
    nlinarith
  have at1 : bell v w 1 d < 0 := by unfold bell; linarith
  have cont : Continuous fun p => bell v w p d := by unfold bell; fun_prop
  obtain ⟨p,⟨a,b⟩,e⟩ := intermediate_value_Ioo' (show (0:ℝ) ≤ 1 by norm_num)
    cont.continuousOn (show (0:ℝ) ∈ Set.Ioo (bell v w 1 d) (bell v w 0 d) from ⟨at1,at0⟩)
  refine ⟨p,⟨a,b,e⟩,?_⟩
  rintro x ⟨_,u,vx⟩
  rcases lt_trichotomy x p with h|h|h
  · exact ((no_second_root adv hd h b vx).ne e).elim
  · exact h
  · exact ((no_second_root adv hd h u e).ne vx).elim

/-- A single enforceable transfer has a normalized cost cap. This
participation comparison is with stasis, holding the release order fixed. -/
theorem payment {v w cap : ℝ} (bad : v < 0) :
    (∃ z : ℝ, 0 ≤ z ∧ z ≤ cap ∧ 0 ≤ v+z ∧ 0 ≤ w-z) ↔
    0 ≤ v+w ∧ -v ≤ cap := by
  constructor
  · rintro ⟨z,_,a,b,c⟩
    constructor <;> linarith
  · rintro ⟨a,b⟩
    exact ⟨-v,by linarith,b,by linarith,by linarith⟩

end
end ResearchLab.FirstMove
