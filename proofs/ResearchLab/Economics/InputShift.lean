import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! Compare a change in purchases, or ask what a single aggregate share identifies.
The two exercises have independent populations and units. -/
namespace ResearchLab.InputShift

/-- Change in one input requirement at a fixed vintage of coefficients.
The new service is incremental. Existing uses within the old bundle remain there. -/
def change (old new removed added : ℝ) : ℝ := added * new - removed * old

theorem increase_iff {old new removed added : ℝ} (h : 0 < new) :
    0 < change old new removed added ↔ removed * old / new < added := by
  rw [div_lt_iff₀ h, change, sub_pos]

/-- In a unit mass, x goes from producer class p to buyer group b.
The four entries are the only cells once the two margins and x are fixed. -/
def allocation (p b x : ℝ) : Prop :=
  0 ≤ x ∧ 0 ≤ p - x ∧ 0 ≤ b - x ∧ 0 ≤ 1 - p - b + x

theorem feasible_iff (p b x : ℝ) :
    allocation p b x ↔ max 0 (p + b - 1) ≤ x ∧ x ≤ min p b := by
  rw [allocation, max_le_iff, le_min_iff]
  constructor
  · rintro ⟨hx, hp, hb, h⟩
    exact ⟨⟨hx, by linarith⟩, by linarith, by linarith⟩
  · rintro ⟨⟨hx, h⟩, hp, hb⟩
    exact ⟨hx, by linarith, by linarith, by linarith⟩

/-- Every fraction of this small buyer's orders is compatible with the same
producer share, including the proportional allocation. -/
theorem any_share {p b r : ℝ} (hb : 0 < b) (small : b ≤ p) (other : b ≤ 1 - p)
    (lo : 0 ≤ r) (hi : r ≤ 1) :
    allocation p b (b * r) ∧ b * r / b = r := by
  have hr := mul_nonneg hb.le lo
  have hr' : b * r ≤ b := by simpa using mul_le_mul_of_nonneg_left hi hb.le
  refine ⟨⟨hr, by linarith, by linarith, by linarith⟩, ?_⟩
  rw [div_eq_iff hb.ne', mul_comm]

end ResearchLab.InputShift
