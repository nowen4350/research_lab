import Mathlib.Algebra.Order.Archimedean.Real.Basic
import Mathlib.Algebra.Order.Floor.Semiring
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-! Voluntary division versus costly competition for priority.
A unit of effort costs one and victory has value v to this player.
The outside game is the two-player ratio contest. No interpretation
of its costs as a probability of conflict is assumed. -/
namespace ResearchLab.QuotaContest

noncomputable def payoff (v x y : ℝ) := v*x/(x+y)-x
noncomputable def effort (v w : ℝ) := v^2*w/(v+w)^2
noncomputable def share (v w : ℝ) := v/(v+w)

/-- Global best response, checked by completing a square. The opponent's
equilibrium effort is strictly positive so there is no tie at the origin. -/
theorem gap {v w x : ℝ} (hv : 0 < v) (hw : 0 < w) (hx : 0 ≤ x) :
    v*share v w^2 - payoff v x (effort w v) =
      (x-effort v w)^2/(x+effort w v) := by
  have h : 0 < x + effort w v := by unfold effort; positivity
  unfold payoff
  have hh : x+effort w v ≠ 0 := ne_of_gt h
  field_simp
  unfold effort share
  rw [add_comm w v]
  field_simp
  ring

theorem best {v w : ℝ} (hv : 0 < v) (hw : 0 < w) :
    payoff v (effort v w) (effort w v) = v*share v w^2 ∧
    ∀ x : ℝ, 0 ≤ x → payoff v x (effort w v) ≤ payoff v (effort v w) (effort w v) := by
  have hz : 0 < effort v w := by unfold effort; positivity
  have hz' : 0 < effort w v := by unfold effort; positivity
  have a := gap hv hw hz.le
  rw [sub_self] at a
  have eq : payoff v (effort v w) (effort w v) = v*share v w^2 := by
    norm_num at a
    linarith
  refine ⟨eq,fun x hx => ?_⟩
  rw [eq]
  exact sub_nonneg.mp (by rw [gap hv hw hx]; positivity)

theorem cost {v w : ℝ} (hv : 0 < v) (hw : 0 < w) :
    effort v w + effort w v = v*w/(v+w) := by
  unfold effort
  rw [add_comm w v]
  field_simp

/-- A binding randomization over the two endpoints at the contest odds
improves both parties strictly, whatever the number of items. -/
theorem lottery {v w : ℝ} (hv : 0 < v) (hw : 0 < w) :
    share v w + share w v = 1 ∧ v*share v w^2 < v*share v w ∧
    w*share w v^2 < w*share w v := by
  have h : share v w + share w v = 1 := by
    unfold share
    rw [add_comm w v,← add_div]
    exact div_self (by positivity)
  have x : 0 < share v w := by unfold share; positivity
  have y : 0 < share w v := by unfold share; positivity
  refine ⟨h,mul_lt_mul_of_pos_left ?_ hv,mul_lt_mul_of_pos_left ?_ hw⟩
  · nlinarith [mul_pos x y]
  · nlinarith [mul_pos x y]

/-- Count the transferable units in excess of each side's certain base.
The preferred endpoints maximize different portfolios. -/
def quota (d : ℕ) (a b : ℝ) : Prop :=
  ∃ x y : ℕ, x + y = d ∧ (d:ℝ)*a^2 ≤ x ∧ (d:ℝ)*b^2 ≤ y

theorem swap (d : ℕ) (a b : ℝ) : quota d a b ↔ quota d b a := by
  constructor <;> rintro ⟨x,y,s,hx,hy⟩ <;> exact ⟨y,x,by omega,hy,hx⟩

/-- If the weaker player needs less than one unit, give it one.
Otherwise rounding its outside payoff up costs at most one more unit. -/
theorem ordered {d : ℕ} (hd : 0 < d) {a b : ℝ} (ha : 0 < a) (hb : 0 < b)
    (sum : a+b=1) (order : a ≤ b) :
    quota d a b ↔ (d:ℝ)*b^2 + 1 ≤ d := by
  have dp : (0:ℝ) < d := by exact_mod_cast hd
  constructor
  · rintro ⟨x,y,eq,hx,hy⟩
    have pos : (0:ℝ) < x := lt_of_lt_of_le (by positivity) hx
    have x1 : (1:ℝ) ≤ x := by
      have pos' : 0 < x := by exact_mod_cast pos
      exact_mod_cast pos'
    have eq' : (x:ℝ) + y = d := by exact_mod_cast eq
    linarith
  · intro bound
    suffices ∃ x : ℕ, (d:ℝ)*a^2 ≤ x ∧ (x:ℝ) + d*b^2 ≤ d by
      obtain ⟨x,l,u⟩ := this
      have xle : x ≤ d := by
        have h : (x:ℝ) ≤ d := by linarith [show (0:ℝ) ≤ d*b^2 by positivity]
        exact_mod_cast h
      refine ⟨x,d-x,by omega,l,?_⟩
      rw [Nat.cast_sub xle]
      linarith
    by_cases small : (d:ℝ)*a^2 ≤ 1
    · exact ⟨1,by simpa using small,by push_cast; linarith⟩
    · refine ⟨⌈(d:ℝ)*a^2⌉₊,Nat.le_ceil _,?_⟩
      have room : (d:ℝ)*a^2 + 1 + d*b^2 ≤ d := by
        have h : 2*a^2+b^2 ≤ 1 := by
          nlinarith [mul_le_mul_of_nonneg_left order ha.le, congrArg (fun z:ℝ => z^2) sum]
        have r := mul_le_mul_of_nonneg_left h dp.le
        linarith
      have := Nat.ceil_lt_add_one (show (0:ℝ) ≤ d*a^2 by positivity)
      linarith

theorem any_order {d : ℕ} (hd : 0 < d) {a b : ℝ} (ha : 0 < a) (hb : 0 < b)
    (sum : a+b=1) :
    quota d a b ↔ (d:ℝ)*(max a b)^2 + 1 ≤ d := by
  rcases le_total a b with h|h
  · rw [max_eq_right h]
    exact ordered hd ha hb sum h
  · rw [max_eq_left h, swap]
    exact ordered hd hb ha (by linarith) h

theorem one {a b : ℝ} (ha : 0 < a) (hb : 0 < b) (sum : a+b=1) :
    ¬ quota 1 a b := by
  rw [any_order (by decide : 0 < 1) ha hb sum]
  have pos : 0 < max a b := ha.trans_le (le_max_left _ _)
  push_cast
  nlinarith

end ResearchLab.QuotaContest
