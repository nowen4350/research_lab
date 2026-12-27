import ResearchLab.Economics.Authority
import Mathlib.Tactic.NormNum

namespace Studies.Collective
open ResearchLab.Authority

/-- A numerical counterexample to inferring voluntary agreement from calm. -/
theorem comparison :
    incidence 100 100 20 32 (1/4) = 0 ∧ ¬invokes 100 100 20 32 (1/4) ∧
    incidence 100 100 20 8 (1/4) = 1/4 ∧
    incidence 100 100 20 8 (3/4) = 0 ∧ invokes 100 100 20 8 (3/4) ∧
    ¬resists 100 100 (3/4) := by
  norm_num [incidence, invokes, resists]

/-- NE, Midwest, West and South, in that order. a,b,c,d are early starts.
For a positive threshold q, w,x,y,z count late starts in regions retaining
at least q of their earlier deaths per start. Each count is zero outside the
set, so the corresponding inequality still holds. -/
theorem regions {a b c d w x y z q : ℝ}
    (na : 0 ≤ a) (nb : 0 ≤ b) (nc : 0 ≤ c)
    (early : a+b+c+d = 20150)
    (ne : 22*(q*w) ≤ 3*a) (mw : 42*(q*x) ≤ 4*b)
    (west : 18*(q*y) ≤ 0*c) (south : 62*(q*z) ≤ 24*d) :
    q*(w+x+y+z) ≤ 7800 := by
  simp only [mul_add]
  linarith

end Studies.Collective
