import ResearchLab.Economics.Incidence
import ResearchLab.Economics.Capital
import Mathlib.Tactic.NormNum

namespace Studies.Income

open ResearchLab.Capital ResearchLab.Flow ResearchLab.Incidence

/-- One job and one slot on the first day. The single kit keeps the maximal
    quantity unchanged across all the fees used in the accounting example. -/
theorem one_order (fee q : Nat) (feasiblePrice : fee ≤ 100) :
    attainable (fun _ => 1) (fun _ => 1) 1 1 110 fee 10 q ↔ q ≤ 1 := by
  rw [attainable_iff, ← deadline_iff]
  simp only [greedy, total, affordable]
  omega

/-- Foreign purchasing firm, domestic vendor and half of both payrolls
    domestic. Wage bill falls from 60 to 30. -/
theorem domestic_change (fee : ℝ) :
    account 0 1 (1/2) fee 30 - account 0 1 (1/2) 100 60 = fee - 85 := by
  rw [difference]
  ring

theorem reversal :
    (∀ p, payoff 40 30 p ≤ payoff 40 30 40) ∧
    account 0 1 (1/2) 100 30 - account 0 1 (1/2) 100 60 = 15 ∧
    account 0 1 (1/2) 40 30 - account 0 1 (1/2) 100 60 = -45 ∧
    ((80 - 30 : ℝ) > 100 - 60 ∧ account 0 1 (1/2) 80 30 < account 0 1 (1/2) 100 60) := by
  refine ⟨(ceiling_optimal_iff _ _).mpr (by norm_num), ?_, ?_, ?_⟩
  · rw [domestic_change]
    norm_num
  · rw [domestic_change]
    norm_num
  · norm_num [account]

end Studies.Income
