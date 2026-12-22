import Econlib.Preferences.Basic
import EconCSLib.GameTheory.StrategicGame.BestResponse
import ResearchLab.Information

/-! What if the person choosing automation does not pay downstream review costs? -/
namespace ResearchLab

open Econlib.Preferences

variable {Player : Type*} [DecidableEq Player]

/-- If the chooser's payoff is unchanged at every profile, payoff changes for
other teams cannot turn a best response into a strictly improvable choice. -/
theorem no_preferred_switch (G : StrategicGame Player ℝ) (σ : G.Profile)
    (i : Player) (revised : G.Profile → Player → ℝ)
    (unchanged : ∀ τ, revised τ i = G.payoff τ i) (best : IsBestResponse G σ i) :
    ∀ s : G.strategy i,
      ¬ (preferenceOfRealUtility (fun τ => revised τ i)).lt (G.deviate σ i s) σ := by
  have still := (IsBestResponse.congr_payoff G σ i unchanged).mp best
  intro s
  rw [preferenceOfUtilityIn_lt_iff]
  exact not_lt_of_ge (still s)

/-- All terms use the same units. The private cost excludes downstream rework.
The joint cost includes it. The fee is paid once, by the chooser. -/
theorem automation_gap (before after fee rework : ℝ) :
    (after + fee < before ∧ before < after + fee + rework) ↔
    (fee < before - after ∧ before - after < fee + rework) := by
  rw [fee_threshold, sub_lt_iff_lt_add]
  rw [add_assoc, add_comm after]

/-- A choice is evaluated by the negative of its cost. False = manual,
true = automated. The comparison is strict on both sides. -/
theorem preference_reversal (before after fee rework : ℝ) :
    let utility := fun (extra : ℝ) (auto : Bool) =>
      -(if auto then after + fee + extra else before)
    ((preferenceOfRealUtility (utility 0)).lt true false ∧
     (preferenceOfRealUtility (utility rework)).lt false true) ↔
    (fee < before - after ∧ before - after < fee + rework) := by
  simp only [preferenceOfUtilityIn_lt_iff, Bool.false_eq_true, if_false, if_true,
    add_zero, neg_lt_neg_iff]
  exact automation_gap before after fee rework

end ResearchLab
