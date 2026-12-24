import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! Input and output are end levels divided by positive starting levels.
A fall in input per unit of output is a positive reduction. -/

namespace ResearchLab.Intensity

noncomputable def reduction (input output : ℝ) : ℝ := 1 - input / output

theorem meets_iff {input output goal : ℝ} (pos : 0 < output) :
    goal ≤ reduction input output ↔ input ≤ (1 - goal) * output := by
  rw [reduction, le_sub_comm, div_le_iff₀ pos]

/-- Both omitted amounts are measured in units of total starting input.
The reported reduction refers only to the included component. -/
theorem scope_iff {output : ℝ} (pos : 0 < output)
    (reported goal omittedStart omittedEnd : ℝ) :
    goal ≤ reduction ((1 - omittedStart) * (1 - reported) * output + omittedEnd) output ↔
      omittedEnd ≤ (reported - goal + omittedStart * (1 - reported)) * output := by
  rw [meets_iff pos]
  constructor <;> intro h <;> linarith only [h]

/-- A rectangular range of positive growth factors gives an enclosure.
No distribution or independence of the two measurements is assumed. -/
theorem bounds {input output low high floor ceiling : ℝ} (pos : 0 < output)
    (lo : low ≤ output) (hi : output ≤ high)
    (hf : floor ≤ 1) (hc : ceiling ≤ 1)
    (small : input ≤ (1 - floor) * low)
    (large : (1 - ceiling) * high ≤ input) :
    floor ≤ reduction input output ∧ reduction input output ≤ ceiling := by
  constructor
  · rw [meets_iff pos]
    exact small.trans (mul_le_mul_of_nonneg_left lo (sub_nonneg.mpr hf))
  · rw [reduction, sub_le_comm, le_div_iff₀ pos]
    exact (mul_le_mul_of_nonneg_left hi (sub_nonneg.mpr hc)).trans large

/-- When domestic supply grows more slowly in absolute units than demand,
it can still cover a larger share. The lower threshold is the old share
times the change in demand. All four quantities use the same unit. -/
theorem share_and_gap_iff {p₀ p₁ c₀ c₁ : ℝ} (h₀ : 0 < c₀) (h₁ : 0 < c₁) :
    p₀ / c₀ < p₁ / c₁ ∧ c₀ - p₀ < c₁ - p₁ ↔
      p₀ / c₀ * (c₁ - c₀) < p₁ - p₀ ∧ p₁ - p₀ < c₁ - c₀ := by
  rw [div_lt_div_iff₀ h₀ h₁, div_mul_eq_mul_div, div_lt_iff₀ h₀]
  constructor <;> rintro ⟨h, k⟩ <;> constructor <;> linarith

end ResearchLab.Intensity
