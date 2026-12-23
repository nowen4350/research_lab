import ResearchLab.Economics.Mixtures
import Mathlib.Tactic.Linarith

namespace Studies.Construction
open Finset ResearchLab.Economics

/-- In GW of facility power, the same distribution of build times by MW
applies to each starting month. Python checks the numerical inequality
separately for every permitted delay on the archived construction series. -/
theorem operating_ceiling (delays : Finset ℕ) (weight backlog openings : ℕ → ℝ)
    (nonneg : ∀ d ∈ delays, 0 ≤ weight d) (total : ∑ d ∈ delays, weight d = 1)
    (inventory : ∑ d ∈ delays, weight d * backlog d = 58)
    (certificate : ∀ d ∈ delays, 72 * backlog d + 100 * openings d ≤ 6925) :
    (∑ d ∈ delays, weight d * openings d) ≤ 2749 / 100 := by
  have h := mixture_bound delays weight backlog openings 72 100 6925 nonneg total certificate
  rw [inventory] at h
  linarith

end Studies.Construction
