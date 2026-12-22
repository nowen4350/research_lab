import ResearchLab.Economics.Stocks
import Mathlib.Data.Finset.Max

namespace ResearchLab.Economics
open Finset

/-- A bounded lossless inventory with a freely chosen opening level exists iff the
full swing of cumulative net inflow fits. Include time zero and the closing boundary. -/
theorem buffer_iff (net : ℕ → ℝ) (n : ℕ) (cap : ℝ) :
    (∃ s : ℕ → ℝ, (∀ t ≤ n, 0 ≤ s t ∧ s t ≤ cap) ∧
      ∀ t < n, s (t + 1) - s t = net t) ↔
    (∀ i ≤ n, ∀ j ≤ n,
      (∑ t ∈ range i, net t) - (∑ t ∈ range j, net t) ≤ cap) := by
  constructor
  · rintro ⟨s, fits, step⟩ i hi j hj
    have prefix_sum (k : ℕ) (hk : k ≤ n) : ∑ t ∈ range k, net t = s k - s 0 := by
      exact (sum_congr rfl fun t ht => (step t (lt_of_lt_of_le (mem_range.mp ht) hk)).symm).trans
        (sum_range_sub s k)
    rw [prefix_sum i hi, prefix_sum j hj, sub_sub_sub_cancel_right]
    exact (sub_le_self _ (fits j hj).1).trans (fits i hi).2
  · intro swing
    let c := fun k => ∑ t ∈ range k, net t
    obtain ⟨m, hm, low⟩ := (range (n + 1)).exists_min_image c
      ⟨0, mem_range.mpr (Nat.zero_lt_succ n)⟩
    refine ⟨fun k => c k - c m, ?_, ?_⟩
    · intro t ht
      exact ⟨sub_nonneg.mpr (low t (mem_range.mpr (Nat.lt_succ_of_le ht))),
        swing t ht m (Nat.le_of_lt_succ (mem_range.mp hm))⟩
    · intro t _
      dsimp [c]
      rw [sub_sub_sub_cancel_right, sum_range_succ, add_sub_cancel_left]

/-- If all observed active units are installed, and capacity and shipments are upper
bounds, every integer count in the interval is feasible. No attrition in this cohort. -/
theorem partial_count_iff (shipped active capacity installed : ℕ) :
    (∃ waiting idle : ℕ, shipped = waiting + installed ∧
      installed = idle + active ∧ installed ≤ capacity) ↔
    active ≤ installed ∧ installed ≤ min capacity shipped := by
  constructor
  · rintro ⟨waiting, idle, h₁, h₂, h₃⟩
    omega
  · intro h
    exact ⟨shipped - installed, installed - active, by omega, by omega, by omega⟩

end ResearchLab.Economics
