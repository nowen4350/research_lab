import Std.Tactic

namespace Pooling

-- With common positive probability scale d, a forecast x means x/d,
-- and t/d is the event probability. Multiply expected Brier by d^3.
def score (d t x : Int) := t * (d - x)^2 + (d - t) * x^2

theorem excess (d t x : Int) :
    score d t x - score d t t = d * (x - t)^2 := by
  unfold score
  grind

-- Given a fixed prior m with weight w and a raw estimate x with weight n,
-- the pooled prediction is (n*x + w*m)/(n+w). Clear the denominator.
theorem pooled_error (n w x m t : Int) :
    n*x + w*m - (n+w)*t = n*(x-t) + w*(m-t) := by
  grind

-- Assume raw error has mean zero and second moment v. For fixed m, t and
-- nonnegative weights with n+w > 0 the scaled squared-error difference is:
theorem risk_difference (n w v m t : Int) :
    n^2*v + w^2*(m-t)^2 - (n+w)^2*v =
      w*(w*(m-t)^2 - (2*n+w)*v) := by
  grind

theorem improves (n w v m t : Int) (hw : 0 < w) :
    n^2*v + w^2*(m-t)^2 < (n+w)^2*v ↔ w*(m-t)^2 < (2*n+w)*v := by
  have h := risk_difference n w v m t
  constructor
  · intro better
    apply Classical.byContradiction
    intro fail
    have nonneg := Int.mul_nonneg (Int.le_of_lt hw) (show 0 ≤ w*(m-t)^2 - (2*n+w)*v by omega)
    omega
  · intro bound
    have neg := Int.mul_neg_of_pos_of_neg hw (show w*(m-t)^2 - (2*n+w)*v < 0 by omega)
    omega

end Pooling
