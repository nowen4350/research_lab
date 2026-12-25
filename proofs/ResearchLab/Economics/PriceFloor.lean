import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! A benchmark contract. Per-unit amounts for one eligible designation.
    No assumption that a real sale occurs or clears at the benchmark. -/

namespace ResearchLab.PriceFloor

variable (floor benchmark share price : ℝ)

noncomputable def transfer :=
  max 0 (floor - benchmark) - share * max 0 (benchmark - floor)

/-- The contracted benchmark plus the transfer. The coefficient share
    can change across phases of the contract. -/
theorem covered :
    benchmark + transfer floor benchmark share =
    floor + (1-share) * max 0 (benchmark-floor) := by
  unfold transfer
  rcases le_total floor benchmark with h | h
  · rw [max_eq_left (by linarith : floor-benchmark ≤ 0),
      max_eq_right (by linarith : 0 ≤ benchmark-floor)]
    ring
  · rw [max_eq_right (by linarith : 0 ≤ floor-benchmark),
      max_eq_left (by linarith : benchmark-floor ≤ 0)]
    ring

/-- A lower realized price leaves basis risk even below the benchmark floor. -/
theorem basis :
    price + transfer floor benchmark share < floor ↔
      (1-share)*max 0 (benchmark-floor) < benchmark-price := by
  have := covered floor benchmark share
  constructor <;> intro <;> linarith

/-- Physical quantity and the benchmark alone do not identify the seller's
    net. Even with sale at benchmark, third-party transfers matter. -/
theorem parties (q cost : ℝ) :
    q * (price + transfer floor benchmark share - cost) +
      (-q * transfer floor benchmark share) = q * (price-cost) := by ring

/-- Two phases of the same contract, identical quantities and sales.
    A larger upside share moves value only above the floor. -/
theorem phase (other : ℝ) :
    transfer floor benchmark share - transfer floor benchmark other =
      (other-share)*max 0 (benchmark-floor) := by
  unfold transfer
  ring

end ResearchLab.PriceFloor
