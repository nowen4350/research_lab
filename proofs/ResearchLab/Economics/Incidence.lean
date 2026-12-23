import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! One business buys a design from another. Final receipts and everything
    outside the price and wage bill are held fixed. All money in one period. -/

namespace ResearchLab.Incidence

/-- Contributions of a fee and a wage bill to the selected group's receipts.
    b, v and w are its shares in buyer residuals, vendor residuals and wages.
    The identities themselves do not need bounds on those weights. -/
def account (b v w fee wages : ℝ) : ℝ :=
  -b * fee + v * (fee - wages) + w * wages

theorem difference (b v w before after payroll revised : ℝ) :
    account b v w after revised - account b v w before payroll =
      (b - v) * (before - after) + (v - w) * (payroll - revised) := by
  unfold account
  ring

theorem balance (b v w fee wages : ℝ) :
    account b v w fee wages + account (1-b) (1-v) (1-w) fee wages = 0 := by
  unfold account
  ring

/-- The group loses exactly when its net exposure to the fee reduction
    exceeds its gain on the change in payroll. No pass-through rule required. -/
theorem loss_iff (b v w before after payroll revised : ℝ) :
    account b v w after revised < account b v w before payroll ↔
      (v - w) * (payroll - revised) < (v - b) * (before - after) := by
  rw [← sub_neg, difference]
  constructor <;> intro h <;> linarith

/-- An optional behavioral model. One buyer accepts through a hard ceiling
    including ties. All remaining cost is avoidable if there is no sale. -/
noncomputable def payoff (ceiling cost quote : ℝ) : ℝ :=
  if quote ≤ ceiling then quote - cost else 0

/-- Quoting the buyer's outside cost maximizes payoff exactly when that sale
    covers avoidable cost. A quote above the ceiling is the no-sale option. -/
theorem ceiling_optimal_iff (ceiling cost : ℝ) :
    (∀ p, payoff ceiling cost p ≤ payoff ceiling cost ceiling) ↔ cost ≤ ceiling := by
  simp only [payoff, le_refl, if_true]
  constructor
  · intro h
    have decline := h (ceiling + 1)
    rw [if_neg (by linarith : ¬ ceiling + 1 ≤ ceiling)] at decline
    linarith
  · intro viable p
    split <;> linarith

/-- With real quotes, if a buyer leaves at equality and a strictly profitable
    sale is possible, any quote can be improved. There is no maximizer. -/
theorem no_best_strict (ceiling cost : ℝ) (viable : cost < ceiling) :
    let net := fun p => if p < ceiling then p - cost else 0
    ∀ p, ∃ q, net p < net q := by
  intro net p
  by_cases accepted : p < ceiling
  · refine ⟨(p + ceiling) / 2, ?_⟩
    dsimp [net]
    rw [if_pos accepted, if_pos (by linarith : (p + ceiling) / 2 < ceiling)]
    linarith
  · refine ⟨(cost + ceiling) / 2, ?_⟩
    dsimp [net]
    rw [if_neg accepted, if_pos (by linarith : (cost + ceiling) / 2 < ceiling)]
    linarith

end ResearchLab.Incidence
