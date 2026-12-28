import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination

/-! Continuous bounds for an affine current ramp and its integrated charge. -/
namespace ResearchLab.Ramp

/-- The balance relation maps a voltage interval to an interval of off fractions. -/
theorem fraction_bounds (u m g lo hi : ℝ)
    (hu : 0 < u + m) (h : (1 - g) * u = g * m)
    (hl : lo * (u + m) ≤ u) (hh : u ≤ hi * (u + m)) :
    lo ≤ g ∧ g ≤ hi := by
  constructor
  · apply le_of_mul_le_mul_right _ hu
    nlinarith
  · apply le_of_mul_le_mul_right _ hu
    nlinarith

/-- A peak limit holds throughout an interval if the two endpoint tests pass.
The physical balances are g * mean = load and half swing = b * g. -/
theorem peak_limit (lo hi g b B i top mean limit : ℝ)
    (hg : 0 < g) (hl : lo ≤ g) (hh : g ≤ hi)
    (hB : 0 ≤ B) (hb : b ≤ B) (hi' : i ≤ top) (avg : g * mean = i)
    (left : top + B * lo ^ 2 ≤ limit * lo)
    (right : top + B * hi ^ 2 ≤ limit * hi) :
    mean + b * g ≤ limit := by
  have h : top + B * g ^ 2 ≤ limit * g := by
    by_cases edge : B * (g + lo) ≤ limit
    · nlinarith only [left, mul_le_mul_of_nonneg_right edge (sub_nonneg.mpr hl)]
    · have back : limit ≤ B * (hi + g) := by
        linarith [mul_le_mul_of_nonneg_left (hl.trans hh) hB]
      nlinarith only [right, mul_le_mul_of_nonneg_right back (sub_nonneg.mpr hh)]
  apply le_of_mul_le_mul_left _ hg
  nlinarith only [avg, hi', h, mul_le_mul_of_nonneg_right hb (sq_nonneg g)]

/-- Charge above the minimum times frequency. s is progress through the off
interval, base is the on-time deficit times frequency, x the ramp coefficient. -/
def charge (base x s : ℝ) : ℝ := base * s + x * s * (1 - s)

/-- Integral of the line from mean+r to mean-r, less constant demand. -/
theorem from_balance (i g mean b s : ℝ) (avg : g * mean = i) :
    g * s * (mean + b * g * (1 - s) - i) = charge (i * (1 - g)) (b * g ^ 2) s := by
  unfold charge
  linear_combination s * avg

/-- A single envelope works even when the maximum moves inside the interval. -/
theorem charge_bounds (base x s limit : ℝ) (hs : 0 ≤ s) (ht : s ≤ 1)
    (hp : 0 ≤ base) (hb : base ≤ limit) (hx : 0 ≤ x) (hl : x ≤ limit) :
    0 ≤ charge base x s ∧ charge base x s ≤ limit := by
  have t := sub_nonneg.mpr ht
  have h := mul_le_mul_of_nonneg_left ht hx
  unfold charge
  constructor
  · exact add_nonneg (mul_nonneg hp hs) (mul_nonneg (mul_nonneg hx hs) t)
  · nlinarith only [mul_le_mul_of_nonneg_right hb hs,
      mul_le_mul_of_nonneg_right (h.trans (by simpa using hl)) t]

/-- The on-time estimate is exact if the ramp coefficient is small enough. -/
theorem end_peak (base x s : ℝ) (hs : 0 ≤ s) (ht : s ≤ 1)
    (hx : 0 ≤ x) (hb : x ≤ base) :
    charge base x s ≤ charge base x 1 := by
  have h := (charge_bounds base x s base hs ht (hx.trans hb) le_rfl hx hb).2
  simpa [charge] using h

/-- Otherwise the stationary point is feasible, strictly beats the endpoint
and dominates every possible sample. No time grid is needed. -/
theorem early_peak (base x p : ℝ) (hb : 0 ≤ base) (hx : base < x)
    (hp : 2 * x * p = base + x) :
    0 < p ∧ p < 1 ∧ charge base x 1 < charge base x p ∧
      ∀ s : ℝ, charge base x s ≤ charge base x p := by
  have h : 0 < x := by linarith
  have pos : 0 < p := by nlinarith
  have lt : p < 1 := by nlinarith
  have gap (s : ℝ) : charge base x p - charge base x s = x * (p - s) ^ 2 := by
    unfold charge
    linear_combination (s - p) * hp
  refine ⟨pos, lt, ?_, ?_⟩
  · apply sub_pos.mp
    rw [gap]
    exact mul_pos h (sq_pos_of_ne_zero (sub_ne_zero.mpr lt.ne))
  · intro s
    apply sub_nonneg.mp
    rw [gap]
    exact mul_nonneg h.le (sq_nonneg _)

/-- Pairwise spans compose without assuming independence or aligned extrema. -/
theorem span_sum (v w e f a b : ℝ) (hv : v - w ≤ a) (he : e - f ≤ b) :
    (v + e) - (w + f) ≤ a + b := by linarith

end ResearchLab.Ramp
