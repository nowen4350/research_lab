import ResearchLab.Economics.Buffer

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

end Studies.DataCenters
