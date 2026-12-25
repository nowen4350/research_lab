import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-! Sensitivity of rate comparisons to unobserved outcomes. Rates are
    fractions of the whole population. The two unknown completion fractions
    refer to the respective missing subsets. No independence assumption. -/

namespace ResearchLab.RateComparison

/-- Symmetric accounting identity. Average the two orders in which a
    weight and a conditional rate can change. No causal ordering follows. -/
theorem split (w p x q : ℝ) :
    x*q - w*p = (x-w)*(p+q)/2 + (q-p)*(w+x)/2 := by ring

/-- Can the later rate catch up? The later unresolved group may be at
    most d more likely to qualify than the earlier unresolved group. -/
def Possible (a m b n d : ℝ) : Prop :=
  ∃ x y : ℝ, 0 ≤ x ∧ x ≤ 1 ∧ 0 ≤ y ∧ y ≤ 1 ∧ y ≤ x+d ∧ a+m*x ≤ b+n*y

variable {m n d : ℝ} (a b : ℝ)

/-- If the later missing group has more weight, the most favorable
    admissible completion puts all of that group on the positive side. -/
theorem larger (hm : 0 ≤ m) (h : m ≤ n) (hd : 0 ≤ d) (hd' : d ≤ 1) :
    Possible a m b n d ↔ a+m*(1-d) ≤ b+n := by
  constructor
  · rintro ⟨x,y,_,_,_,hy,hxy,hp⟩
    have u := mul_nonneg (sub_nonneg.mpr h) (sub_nonneg.mpr hy)
    have v := mul_nonneg hm (sub_nonneg.mpr hxy)
    linarith only [u,v,hp]
  · intro h'
    exact ⟨1-d,1,by linarith,by linarith,by norm_num,le_rfl,by linarith,by simpa using h'⟩

/-- With more missing weight in the earlier group, use zero for that group. -/
theorem smaller (hn : 0 ≤ n) (h : n ≤ m) (hd : 0 ≤ d) (hd' : d ≤ 1) :
    Possible a m b n d ↔ a ≤ b+n*d := by
  constructor
  · rintro ⟨x,y,hx,_,_,_,hxy,hp⟩
    have u := mul_nonneg (sub_nonneg.mpr h) hx
    have v := mul_nonneg hn (sub_nonneg.mpr hxy)
    linarith only [u,v,hp]
  · intro h'
    exact ⟨0,d,le_rfl,by norm_num,hd,hd',by simp,by simpa using h'⟩

end ResearchLab.RateComparison
