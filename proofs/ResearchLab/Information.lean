import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Finset.Max
import Mathlib.Data.Real.Basic

/-! Finite decision problems with real losses. An observed signal selects an
action. A constant rule is feasible regardless of the signal's accuracy. -/
namespace ResearchLab

variable {State Signal Action : Type*}

def risk (states : Finset State) (weight : State → ℝ) (loss : State → Action → ℝ)
    (act : State → Action) : ℝ :=
  ∑ s ∈ states, weight s * loss s (act s)

-- The comparison is pointwise, so it also applies to any restricted policy class.
theorem oracle_bound (states : Finset State) (weight : State → ℝ)
    (loss : State → Action → ℝ) (oracle policy : State → Action)
    (hw : ∀ s ∈ states, 0 ≤ weight s)
    (best : ∀ s ∈ states, loss s (oracle s) ≤ loss s (policy s)) :
    risk states weight loss oracle ≤ risk states weight loss policy := by
  exact Finset.sum_le_sum fun s hs => mul_le_mul_of_nonneg_left (best s hs) (hw s hs)

-- The analyst can always ignore the signal. Include all constant choices
-- in the menu; do not assume the signal reveals the underlying state.
theorem free_information (states : Finset State) (weight : State → ℝ)
    (loss : State → Action → ℝ) (signal : State → Signal)
    (menu : Finset (Signal → Action)) (actions : Finset Action)
    (hne : actions.Nonempty) (ignore : ∀ a ∈ actions, (fun _ => a) ∈ menu) :
    ∃ rule ∈ menu, ∀ a ∈ actions,
      risk states weight loss (rule ∘ signal) ≤ risk states weight loss (fun _ => a) := by
  obtain ⟨a, ha⟩ := hne
  obtain ⟨rule, hr, optimal⟩ := menu.exists_min_image
    (fun r => risk states weight loss (r ∘ signal)) ⟨_, ignore a ha⟩
  exact ⟨rule, hr, fun b hb => optimal _ (ignore b hb)⟩

theorem fee_threshold (before after fee : ℝ) :
    after + fee < before ↔ fee < before - after := by
  rw [add_comm, lt_sub_iff_add_lt]

end ResearchLab
