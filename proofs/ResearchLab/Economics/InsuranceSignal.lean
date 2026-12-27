import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! A sender with one type that always engages and one type that can mimic.
After refusal the receiver insures. After engagement it may defer insurance.
The marginal gain to engaging is y - c. The marginal gain to deferring,
after multiplication by a positive scale, is t - x. -/

namespace ResearchLab.InsuranceSignal

def Best (a v : ℝ) : Prop :=
  0 ≤ a ∧ a ≤ 1 ∧ ∀ b : ℝ, 0 ≤ b → b ≤ 1 → b * v ≤ a * v

theorem support (a v : ℝ) : Best a v ↔
    0 ≤ a ∧ a ≤ 1 ∧ (0 < a → 0 ≤ v) ∧ (a < 1 → v ≤ 0) := by
  constructor
  · rintro ⟨ha,hb,h⟩
    refine ⟨ha,hb,?_,?_⟩
    · intro pos
      by_contra! neg
      have := mul_neg_of_pos_of_neg pos neg
      linarith [h 0 (by norm_num) (by norm_num)]
    · intro small
      by_contra! pos
      linarith [h 1 (by norm_num) (by norm_num), mul_lt_mul_of_pos_right small pos]
  · rintro ⟨ha,hb,hp,hn⟩
    refine ⟨ha,hb,?_⟩
    intro b h0 h1
    rcases le_or_gt b a with le|gt
    · rcases eq_or_lt_of_le ha with eq|pos
      · rw [show b = a by linarith]
      exact mul_le_mul_of_nonneg_right le (hp pos)
    · exact mul_le_mul_of_nonpos_right gt.le (hn (by linarith))

def Equilibrium (c t x y : ℝ) : Prop := Best x (y - c) ∧ Best y (t - x)

/-- High net cost keeps the second type out. -/
theorem separate {c t x y : ℝ} (hc : 1 < c) (ht : 0 < t) :
    Equilibrium c t x y ↔ x = 0 ∧ y = 1 := by
  simp only [Equilibrium, support]
  constructor
  · rintro ⟨⟨x0,_,xp,_⟩,⟨_,y1,_,yn⟩⟩
    have hx : x = 0 := by
      by_contra h
      linarith [xp (lt_of_le_of_ne x0 (Ne.symm h))]
    exact ⟨hx, by by_contra h; linarith [yn (lt_of_le_of_ne y1 h)]⟩
  · rintro ⟨rfl,rfl⟩
    constructor <;> refine ⟨by linarith,by linarith,?_,?_⟩ <;> intro <;> linarith

/-- With both thresholds interior the only best responses pin the
engagement rate to the receiver's threshold and deferral to the sender's. -/
theorem mix {c t x y : ℝ} (c0 : 0 < c) (c1 : c < 1) (t0 : 0 < t) (t1 : t < 1) :
    Equilibrium c t x y ↔ x = t ∧ y = c := by
  simp only [Equilibrium, support]
  constructor
  · rintro ⟨⟨x0,x1,xp,xn⟩,⟨y0,y1,yp,yn⟩⟩
    have hx : x = t := by
      rcases lt_trichotomy x t with h|h|h
      · have h' := xn (by linarith)
        linarith [yn (by linarith)]
      · exact h
      · have h' := xp (by linarith)
        linarith [yp (by linarith)]
    exact ⟨hx, by linarith [xp (by linarith),xn (by linarith)]⟩
  · rintro ⟨rfl,rfl⟩
    constructor <;> refine ⟨by linarith,by linarith,?_,?_⟩ <;> intro <;> linarith

/-- Negative net cost makes both types engage even if the receiver insures. -/
theorem pool {c t x y : ℝ} (hc : c < 0) (ht : t < 1) :
    Equilibrium c t x y ↔ x = 1 ∧ y = 0 := by
  simp only [Equilibrium, support]
  constructor
  · rintro ⟨⟨_,x1,_,xn⟩,⟨y0,_,yp,_⟩⟩
    have hx : x = 1 := by
      by_contra h
      linarith [xn (lt_of_le_of_ne x1 h)]
    exact ⟨hx, by by_contra h; linarith [yp (lt_of_le_of_ne y0 (Ne.symm h))]⟩
  · rintro ⟨rfl,rfl⟩
    constructor <;> refine ⟨by linarith,by linarith,?_,?_⟩ <;> intro <;> linarith

end ResearchLab.InsuranceSignal
