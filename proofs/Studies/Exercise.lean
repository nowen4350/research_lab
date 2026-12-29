import ResearchLab.Decision.Exercise
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-!
Illustrative American put on one share. Prices and payoffs are in cash
units. The initial spot is 90, the strike is 100, and exercise is allowed
at dates 0, 1 and 2. No dividends, fees or extra signals. We price by
optimal discounted expectation under the specified risk-neutral law.
-/

namespace Studies.Exercise

open ResearchLab.Decision.Exercise

noncomputable section

def put : Model ℝ where
  payoff s := max (100 - s) 0
  up s := 4 / 3 * s
  down s := 2 / 3 * s
  q _ := 2 / 3
  prob _ := by norm_num
  discount := 9 / 10
  positive := by norm_num

/-- Both moves have positive probability. One cash unit grows to 10/9,
and the discounted conditional mean of the next stock price is spot. -/
theorem risk_neutral (s : ℝ) :
    0 < put.q s ∧ put.q s < 1 ∧ put.discount * (10 / 9) = 1 ∧
    step put s (put.up s) (put.down s) = s := by
  norm_num [put, step]
  ring

/-- Date-one value of holding to expiry. -/
def hold (s : ℝ) : ℝ :=
  step put s (put.payoff (put.up s)) (put.payoff (put.down s))

/-- Waiting wins 6 to 0 after up. Exercise wins 40 to 30 after down. -/
theorem first_move :
    put.up 90 = 120 ∧ put.payoff 120 = 0 ∧ hold 120 = 6 ∧
    put.down 90 = 60 ∧ put.payoff 60 = 40 ∧ hold 60 = 30 := by
  norm_num [hold, step, put, max_def]

/-- Continue initially, then exercise after a down move only. -/
def exerciseDown : Strategy 2 := .wait (.wait .exercise .exercise) .exercise

theorem optimal_policy : optimal put 2 90 = exerciseDown := by
  norm_num [optimal, value, step, put, max_def, exerciseDown]

/-- Attained time-zero price and upper bound over all adapted plans. -/
theorem american_put :
    expected put exerciseDown 90 = 78 / 5 ∧
    ∀ π : Strategy 2, expected put π 90 ≤ 78 / 5 := by
  have price : value put 2 90 = 78 / 5 := by
    norm_num [value, step, put, max_def]
  rw [← optimal_policy, attain, ← price]
  exact ⟨rfl, fun π => upper put π 90⟩

/-- Exclude early exercise on both branches. -/
def expiryOnly : Strategy 2 :=
  .wait (.wait .exercise .exercise) (.wait .exercise .exercise)

/-- Restricting exercise to expiry lowers the time-zero value by three cash units. -/
theorem expiry_gap :
    expected put expiryOnly 90 = 63 / 5 ∧
    expected put expiryOnly 90 < expected put exerciseDown 90 := by
  rw [american_put.1]
  norm_num [expected, step, put, expiryOnly, max_def]

/-- Invalid at date one. The holder sees the last move before choosing
between immediate cash and the discounted terminal payoff. -/
def preview (s : ℝ) : ℝ :=
  put.q s * max (put.payoff s) (put.discount * put.payoff (put.up s)) +
  (1 - put.q s) * max (put.payoff s) (put.discount * put.payoff (put.down s))

theorem preview_gap :
    step put 90 (preview (put.up 90)) (preview (put.down 90)) = 17 ∧
    ∀ π : Strategy 2, expected put π 90 < 17 := by
  constructor
  · norm_num [preview, step, put, max_def]
  · intro π
    exact lt_of_le_of_lt (american_put.2 π) (by norm_num)

end

end Studies.Exercise
