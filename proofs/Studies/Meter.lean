import ResearchLab.Information.Measurement
import Mathlib.Tactic.NormNum

namespace Studies.Meter
open ResearchLab.Information

/-- Two checks, each with a base fee of 1/10 loss unit. The meter reads one
unit high or low with equal probability conditional on an error. The exact
planner supplies the five bounds. Reading domestic use and inventory change
always recovers output and never requires the meter. -/
structure Calibration (meter other : Menu) : Prop where
  first : ∀ r ∈ meter.plans, r.exposure = 1
  clean : meter.best 0 0 ≤ 767 / 675
  noisy : meter.best (1/100) 0 ≤ 17/15 - 37/33750
  tie : 17/15 ≤ meter.best (1/137) 0
  restClean : other.best 0 0 ≤ 17/15
  restNoisy : other.best (1/100) 0 ≤ 17/15
  fallback : ∃ r ∈ other.plans, r.accurate = 17/15 ∧ r.faulty = 17/15 ∧ r.exposure = 0

variable {meter other : Menu} {p fee : ℝ}

/-- The optimal gains can include a second, answer-dependent purchase.
The premium applies whenever the meter is used, even as a follow-up. -/
theorem advantage (c : Calibration meter other)
    (hp : 0 ≤ p) (hpu : p ≤ 1/100) (hf : 0 ≤ fee) :
    meter.best p fee - other.best p fee = 2/675 * (1 - 137*p) - fee := by
  have hm := meter.exact_line (a := 767/675) (b := -274/675) (t := 1/137)
    c.clean (by linarith [c.noisy]) (by linarith [c.tie]) c.first
    (by norm_num) (by norm_num) hp hpu hf
  have ho : other.best p fee = 17/15 := by
    apply le_antisymm
    · have h := other.upper (a := 17/15) (b := 0) (k := 0)
        c.restClean (by simpa using c.restNoisy) (fun r _ => r.nonneg)
        (by norm_num) hp hpu hf
      simpa using h
    · obtain ⟨r, hr, ha, hb, he⟩ := c.fallback
      refine le_trans ?_ (other.feasible hr p fee)
      unfold Plan.gain
      rw [ha, hb, he]
      linarith
  rw [hm, ho]
  linarith

/-- Strictly prefer the meter exactly below this joint price and error boundary. -/
theorem meter_first_iff (c : Calibration meter other)
    (hp : 0 ≤ p) (hpu : p ≤ 1/100) (hf : 0 ≤ fee) :
    other.best p fee < meter.best p fee ↔ 137*p + 675/2 * fee < 1 := by
  have h := advantage c hp hpu hf
  constructor <;> intro <;> linarith

end Studies.Meter
