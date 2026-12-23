import ResearchLab.Economics.Buffer
import ResearchLab.Economics.Cohorts
import Mathlib.Tactic.NormNum

namespace Studies.DataCenters

open Finset ResearchLab.Economics

/-- Each step is one hour in GWh with 1 GW of continuous load. With no loss,
no curtailment and unrestricted charge and discharge power, a repeating store
is feasible exactly at annual parity with all differences of prefixes in range. -/
theorem hourly_storage_iff (generation : ℕ → ℝ) (n : ℕ) (cap : ℝ) :
    (∃ s : ℕ → ℝ, (∀ t ≤ n, 0 ≤ s t ∧ s t ≤ cap) ∧
      (∀ t < n, s (t + 1) - s t = generation t - 1) ∧ s n = s 0) ↔
    ((∑ t ∈ range n, (generation t - 1)) = 0 ∧
      ∀ i ≤ n, ∀ j ≤ n,
        (∑ t ∈ range i, (generation t - 1)) - (∑ t ∈ range j, (generation t - 1)) ≤ cap) := by
  have balance (s : ℕ → ℝ) (step : ∀ t < n, s (t + 1) - s t = generation t - 1) :
      ∑ t ∈ range n, (generation t - 1) = s n - s 0 :=
    (sum_congr rfl fun t ht => (step t (mem_range.mp ht)).symm).trans (sum_range_sub s n)
  have h := buffer_iff (fun t => generation t - 1) n cap
  constructor
  · rintro ⟨s, fits, step, cyclic⟩
    exact ⟨(balance s step).trans (sub_eq_zero.mpr cyclic), h.mp ⟨s, fits, step⟩⟩
  · rintro ⟨annual, bounds⟩
    obtain ⟨s, fits, step⟩ := h.mpr bounds
    exact ⟨s, fits, step, sub_eq_zero.mp ((balance s step).symm.trans annual)⟩

/-- GPU counts for an invented closed cohort. Both endpoints and every count
between them fit exactly the same shipment, active-use and slot observations. -/
theorem possible_installations (installed : ℕ) :
    (∃ waiting idle : ℕ, 100 = waiting + installed ∧
      installed = idle + 60 ∧ installed ≤ 90) ↔ 60 ≤ installed ∧ installed ≤ 90 :=
  partial_count_iff 100 60 90 installed

/-- When every site's November hourly mean MW is bounded by that site's peak,
the sum of peaks bounds every common hour and the month's total MWh.
The reported aggregate is taken as exact for this conditional calculation. -/
theorem november_peak_bound (hours : ℕ) (sites : Finset ℕ) (peak : ℕ → ℝ) (draw : ℕ → ℕ → ℝ)
    (limit : ∀ i ∈ sites, ∀ t < hours, draw i t ≤ peak i)
    (reported : ∑ i ∈ sites, peak i = 4833) :
    (∀ t < hours, ∑ i ∈ sites, draw i t ≤ 4833) ∧
    (∑ t ∈ range hours, ∑ i ∈ sites, draw i t) ≤ hours • (4833 : ℝ) := by
  have hour (t : ℕ) (ht : t < hours) : ∑ i ∈ sites, draw i t ≤ 4833 :=
    (sum_le_sum fun i hi => limit i hi t ht).trans_eq reported
  have month : (∑ t ∈ range hours, ∑ i ∈ sites, draw i t) ≤ ∑ _t ∈ range hours, (4833 : ℝ) :=
    sum_le_sum fun t ht => hour t (mem_range.mp ht)
  exact ⟨hour, by simpa only [sum_const, card_range] using month⟩

/-- At least 30 GW enter each year. All cohorts follow the same increasing
GWh per GW curve. If the oldest reaches at least 7008 GWh per GW (80% of
8760 hours), these cohorts alone add at least 210240 GWh over the prior year. -/
theorem annual_build_floor (entry profile : ℕ → ℝ) (n : ℕ)
    (pace : ∀ c ≤ n, 30 ≤ entry c)
    (initial : 0 ≤ profile 0) (ramp : ∀ a < n, profile a ≤ profile (a + 1))
    (mature : 7008 ≤ profile n) :
    210240 ≤ cohortFlow entry profile (n + 1) - cohortFlow entry profile n := by
  calc
    (210240 : ℝ) = 30 * 7008 := by norm_num
    _ ≤ 30 * profile n := mul_le_mul_of_nonneg_left mature (by norm_num)
    _ ≤ _ := cohort_growth_floor entry profile n 30 pace initial ramp

end Studies.DataCenters
