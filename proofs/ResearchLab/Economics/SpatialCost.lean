import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Compare a central service with nearby copies. Radius r indexes output r².
The spatial law is an assumption. The results concern costs at fixed output. -/

namespace ResearchLab.SpatialCost
noncomputable section

def bill (f v t r : ℝ) : ℝ := f + v*r^2 + t*r^3

/-- The efficient radius m minimizes average cost if f = t m³ / 2.
Cross multiplication avoids a division at a zero radius. -/
theorem minimum {f v t m r : ℝ} (hm : 0 ≤ m) (hr : 0 ≤ r)
    (ht : 0 ≤ t) (fix : 2*f = t*m^3) :
    bill f v t m * r^2 ≤ bill f v t r * m^2 := by
  unfold bill
  have hp := mul_nonneg (mul_nonneg ht (sq_nonneg m))
    (mul_nonneg (sq_nonneg (r-m)) (show 0 ≤ 2*r + m by linarith))
  linarith only [hp, congrArg (fun z : ℝ => z * (m^2-r^2)) fix]

/-- The lowest bill among pairs of active sites occurs at equal loads. -/
theorem balanced {f v t x y m : ℝ} (ht : 0 ≤ t) (hx : 0 ≤ x) (hy : 0 ≤ y)
    (hm : 0 ≤ m) (same : x^2 + y^2 = 2*m^2) :
    2 * bill f v t m ≤ bill f v t x + bill f v t y := by
  have h (r : ℝ) (hr : 0 ≤ r) :=
    mul_nonneg ht (mul_nonneg (sq_nonneg (r-m)) (show 0 ≤ 2*r + m by linarith))
  unfold bill
  linarith only [h x hx, h y hy, congrArg (fun z : ℝ => (2*v + 3*t*m)*z) same]

/-- Exact test against every two-site split, with each site drawing on its
own proportional catchment. Nothing here restricts the number of owners. -/
theorem single_iff {f v t r m : ℝ} (ht : 0 ≤ t) (hm : 0 < m)
    (size : r^2 = 2*m^2) :
    (∀ x y : ℝ, 0 < x → 0 < y → x^2 + y^2 = r^2 →
      bill f v t r ≤ bill f v t x + bill f v t y) ↔
      t * (r^3 - 2*m^3) ≤ f := by
  have eq : bill f v t r - 2 * bill f v t m = t*(r^3-2*m^3) - f := by
    unfold bill
    rw [size]
    ring
  constructor
  · intro h
    linarith only [eq, h m m hm hm (by linarith only [size])]
  · intro h x y hx hy s
    exact le_trans (by linarith only [h, eq] : bill f v t r ≤ 2 * bill f v t m)
      (balanced ht hx.le hy.le hm.le (s.trans size))

/-- The same normalized gain on a measured group and a fraction w of that
gain elsewhere. A residual is measured in the same units as its group. -/
def exposed (a b w : ℝ) : ℝ := a + w*b

theorem coverage_iff {a b c d w : ℝ} (more : b < d) :
    exposed a b w < exposed c d w ↔ (a-c)/(d-b) < w := by
  rw [div_lt_iff₀ (sub_pos.mpr more)]
  unfold exposed
  constructor <;> intro h <;> linarith

end
end ResearchLab.SpatialCost
