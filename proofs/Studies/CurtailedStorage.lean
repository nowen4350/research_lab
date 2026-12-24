import ResearchLab.Economics.CurtailedStorage
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

namespace Studies.CurtailedStorage

open Finset ResearchLab.CurtailedStorage

/-- Hourly MWh g serves a constant extra load q in every hour of a repeating
n-hour cycle exactly when supply covers the total and no run of hours needs
more than cap from storage. A run is k hours from hour i. The last clause
continues a run that reaches the end into the first j hours of the next cycle. -/
theorem firm_load_iff (g : ℕ → ℝ) (q : ℝ) (n : ℕ) (cap : ℝ) :
    Repeats (fun t => g t - q) n cap ↔
      0 ≤ ∑ t ∈ range n, (g t - q) ∧
      (∀ i k, i + k ≤ n → ∑ t ∈ range k, (q - g (i+t)) ≤ cap) ∧
      (∀ i k j, i + k = n → j ≤ i →
        ∑ t ∈ range k, (q - g (i+t)) + ∑ t ∈ range j, (q - g t) ≤ cap) := by
  have flip (f : ℕ → ℝ) (k : ℕ) :
      ∑ t ∈ range k, (q - f t) = -∑ t ∈ range k, (f t - q) := by
    rw [← sum_neg_distrib]
    exact sum_congr rfl fun t _ => (neg_sub (f t) q).symm
  have run (i k : ℕ) : ∑ t ∈ range k, (q - g (i+t)) =
      net (fun t => g t - q) i - net (fun t => g t - q) (i+k) := by
    rw [flip (fun t => g (i+t)), net_run]
    ring
  have first (j : ℕ) : ∑ t ∈ range j, (q - g t) = -net (fun t => g t - q) j := flip g j
  rw [repeats_iff]
  constructor
  · rintro ⟨total, inside, across⟩
    refine ⟨total, ?_, ?_⟩
    · intro i k h
      rw [run]
      exact inside i (i+k) (by omega) h
    · intro i k j h hj
      rw [run, first, h, ← sub_eq_add_neg]
      exact across i j hj (by omega)
  · rintro ⟨total, inside, across⟩
    refine ⟨total, ?_, ?_⟩
    · intro i j hij hj
      obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hij
      rw [← run]
      exact inside i k hj
    · intro i j hj hi
      obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hi
      have := across i k j rfl hj
      rwa [run, first, ← sub_eq_add_neg] at this

/-- Four hours supply 0, 3, 2 and 0 MWh against a load of 1 MWh an hour. -/
def supply (t : ℕ) : ℝ := if t = 1 then 3 else if t = 2 then 2 else 0

/-- No run inside the listed hours needs more than 1 MWh. -/
theorem inside_day (i k : ℕ) (h : i + k ≤ 4) :
    ∑ t ∈ range k, (1 - supply (i+t)) ≤ 1 := by
  have ci : i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 ∨ i = 4 := by omega
  have ck : k = 0 ∨ k = 1 ∨ k = 2 ∨ k = 3 ∨ k = 4 := by omega
  rcases ci with rfl | rfl | rfl | rfl | rfl <;>
    rcases ck with rfl | rfl | rfl | rfl | rfl <;>
    first
    | omega
    | norm_num [sum_range_succ, supply]

/-- The last hour and the first form one gap, so the store needs exactly 2 MWh. -/
theorem overnight (cap : ℝ) : Repeats (fun t => supply t - 1) 4 cap ↔ 2 ≤ cap := by
  constructor
  · rintro ⟨s, fits, step, cycle⟩
    have a := step 0 (by omega)
    have b := step 3 (by omega)
    norm_num [supply] at a b
    linarith [(fits 1 (by omega)).1, (fits 3 (by omega)).2]
  · intro h
    refine ⟨fun t => if t = 1 then 0 else if t = 2 ∨ t = 3 then 2 else 1, ?_, ?_, by norm_num⟩
    · intro t _
      dsimp only
      split_ifs <;> constructor <;> linarith
    · intro t ht
      have cases : t = 0 ∨ t = 1 ∨ t = 2 ∨ t = 3 := by omega
      rcases cases with rfl | rfl | rfl | rfl <;> norm_num [supply]

end Studies.CurtailedStorage
