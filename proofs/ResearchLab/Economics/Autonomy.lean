import Mathlib.Data.Nat.Basic
import Mathlib.Data.Int.Basic

/-! Two limits on extrapolation. Time advances in complete production rounds.
A unit maintains itself and can bring at most one additional unit into service.
The permission is the feasible number of additions given the present stock,
after accounting for the rest of the economy. Requests are actual orders,
regardless of how the planner arrived at them. -/

namespace ResearchLab.Autonomy

def active (permit order : ℕ → ℕ) : ℕ → ℕ
  | 0 => 1
  | t + 1 =>
    let x := active permit order t
    x + min (order t) (min x (permit x))

theorem ceiling (permit order : ℕ → ℕ) (t : ℕ) :
    active permit order t ≤ 2 ^ t := by
  induction t with
  | zero => simp [active]
  | succ t ih =>
    rw [active, Nat.pow_succ]
    omega

/-- All output histories are identical up to this point, even if the planner
tries a different order in every round. Only deliveries are observed. -/
theorem same_start (f g order : ℕ → ℕ) (n : ℕ)
    (agree : ∀ x, x ≤ 2 ^ n → min x (f x) = min x (g x))
    (t : ℕ) (h : t ≤ n + 1) : active f order t = active g order t := by
  induction t with
  | zero => rfl
  | succ t ih =>
    have h' : t ≤ n := by omega
    have upper := Nat.le_trans (ceiling g order t)
      (Nat.pow_le_pow_right (by decide : 0 < 2) h')
    simp only [active, ih (by omega)]
    exact congrArg (fun z => active g order t + min (order t) z) (agree _ upper)

/-- The two extremes make any common estimate miss by at least half the
spread on one side. Units can be rescaled to represent fractional estimates. -/
theorem miss (low high estimate radius : ℕ) (h : low + 2 * radius ≤ high) :
    low + radius ≤ estimate ∨ estimate + radius ≤ high := by omega

/-- Scores are measured in a common unit. Only two one-sided error bounds
are required. The winner is chosen by the proxy. -/
theorem transfer {Choice : Type} (actual proxy : Choice → ℤ)
    (winner alternative : Choice) (over under : ℤ)
    (wins : proxy alternative ≤ proxy winner)
    (optimistic : proxy winner ≤ actual winner + over)
    (pessimistic : actual alternative ≤ proxy alternative + under) :
    actual alternative ≤ actual winner + over + under := by omega

/-- Enough separation on the proxy makes the decision strict in the real world. -/
theorem separates {Choice : Type} (actual proxy : Choice → ℤ)
    (winner alternative : Choice) (over under : ℤ)
    (gap : proxy alternative + over + under < proxy winner)
    (optimistic : proxy winner ≤ actual winner + over)
    (pessimistic : actual alternative ≤ proxy alternative + under) :
    actual alternative < actual winner := by omega

/-- A posted price below the outside quote wins all willing demand.
Prices are whole ticks. The seller can decline a loss-making order. -/
def contribution (demand : ℕ → ℕ) (cost outside price : ℕ) : ℕ :=
  if price < outside then demand price * (price - cost) else 0

/-- Lowering the alternative price cannot improve optimized contribution
at fixed costs and demand, even if it increases quantity sold. -/
theorem cheaper_quote (demand : ℕ → ℕ) (cost low high best : ℕ)
    (falls : low ≤ high) (optimal : ∀ p,
      contribution demand cost high p ≤ contribution demand cost high best)
    (p : ℕ) :
    contribution demand cost low p ≤ contribution demand cost high best := by
  apply Nat.le_trans _ (optimal p)
  unfold contribution
  split_ifs <;> omega

theorem parity (demand : ℕ → ℕ) (cost outside price : ℕ) (h : outside ≤ cost) :
    contribution demand cost outside price = 0 := by
  unfold contribution
  split
  · rw [Nat.sub_eq_zero_of_le (by omega), Nat.mul_zero]
  · rfl

end ResearchLab.Autonomy
