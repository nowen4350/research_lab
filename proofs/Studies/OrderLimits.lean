import ResearchLab.Economics.OrderFloor
import Mathlib.Tactic.NormNum

namespace Studies.OrderLimits
open ResearchLab.OrderFloor

/-- The two activity ratios use 10^12 grid points per unit. T has no recorded
production in this accounting slice, so its coordinate is in thousands of
same-year euros instead of multiples of zero. -/
def machinery : Nat := 1808156269031
def households : Nat := 59617463463349
def utilization : Nat := 737

/-- A rounded lower iterate comes from the archived computation. The
certificate condition needs a lower bound on the exact iterate. -/
theorem expansion {I : Type*} (s : Finset I) (a : I → I → ℝ) (d : I → ℝ)
    (nonneg : ∀ i ∈ s, ∀ j ∈ s, 0 ≤ a i j)
    (i : I) (hi : i ∈ s)
    (observed : ↑machinery ≤ (10:ℝ)^12 * stage s a d 44 i) :
    ∀ z, Adequate s a d z → 1.8 < z i := by
  intro z hz
  have h := lower s a d nonneg hz 44 i hi
  norm_num [machinery] at observed
  linarith only [h,observed]

theorem no_multiplier {I : Type*} (s : Finset I) (a : I → I → ℝ) (d : I → ℝ)
    (nonneg : ∀ i ∈ s, ∀ j ∈ s, 0 ≤ a i j)
    (i : I) (hi : i ∈ s) (base : I → ℝ) (zero : base i = 0)
    (observed : ↑households ≤ (10:ℝ)^12 * stage s a d 60 i) (k : ℝ) :
    ¬ ∃ z, Adequate s a d z ∧ ∀ j ∈ s, z j ≤ k * base j := by
  refine absent s a d nonneg 60 i hi ?_ base zero k
  norm_num [households] at observed
  linarith

/-- Pure utilization arithmetic, conditional on a comparable capacity base.
The input is a tenth of a percentage point. -/
theorem hvac (cap r : ℚ) (pos : 0 < cap) :
    2 * ((utilization / 1000 : ℚ) * cap) ≤ r * cap ↔ 1474/1000 ≤ r := by
  rw [twice cap _ r pos]
  norm_num [utilization]

end Studies.OrderLimits
