import Mathlib.Data.Real.Basic

/-!
Finite exercise with two observed moves per period. Values are in cash
units at the current node. Exercise pays once and ends the contract.
The state can include the date and the entire observed history.
-/

namespace ResearchLab.Decision.Exercise

noncomputable section

/-- Conditional on waiting, the up probability at state `s` is `q s`,
even conditional on the holder's past choices and private randomization.
The other move is down. One period of delay multiplies value by `discount`. -/
structure Model (S : Type) where
  payoff : S → ℝ
  up : S → S
  down : S → S
  q : S → ℝ
  prob : ∀ s, 0 ≤ q s ∧ q s ≤ 1
  discount : ℝ
  positive : 0 < discount

/-- A plan with `n` moves left, starting from a known state. Only waiting
reveals the next move. Its two subplans can differ even if prices later
recombine. A private lottery selects a whole plan without consuming time.
In particular one can mix exercise and waiting at every history. At zero
remaining moves every branch ends in the terminal payoff. -/
inductive Strategy : ℕ → Type where
  | exercise {n} : Strategy n
  | wait {n} (up down : Strategy n) : Strategy (n + 1)
  | mix {n} (p : ℝ) (valid : 0 ≤ p ∧ p ≤ 1) (a b : Strategy n) : Strategy n

variable {S : Type} (m : Model S)

/-- Discount the two successor values back one period. -/
def step (s : S) (u d : ℝ) : ℝ :=
  m.discount * (m.q s * u + (1 - m.q s) * d)

/-- Expected discounted payoff of a specified strategy. Only a market
move incurs a discount. -/
def expected : {n : ℕ} → Strategy n → S → ℝ
  | _, .exercise, s => m.payoff s
  | _, .wait u d, s => step m s (expected u (m.up s)) (expected d (m.down s))
  | _, .mix p _ a b, s => p * expected a s + (1 - p) * expected b s

/-- Backward induction compares exercise with the value before the draw. -/
def value : ℕ → S → ℝ
  | 0, s => m.payoff s
  | n + 1, s => max (m.payoff s) (step m s (value n (m.up s)) (value n (m.down s)))

/-- Every adapted plan, including arbitrary real mixing probabilities at
each decision, is bounded by the backward induction value. -/
theorem upper {n : ℕ} (π : Strategy n) (s : S) : expected m π s ≤ value m n s := by
  induction π generalizing s with
  | @exercise n =>
    cases n with
    | zero => exact le_rfl
    | succ n => exact le_max_left _ _
  | wait u d hu hd =>
    rw [expected, value]
    apply le_trans _ (le_max_right _ _)
    apply mul_le_mul_of_nonneg_left _ m.positive.le
    exact add_le_add (mul_le_mul_of_nonneg_left (hu _) (m.prob s).1)
      (mul_le_mul_of_nonneg_left (hd _) (sub_nonneg.mpr (m.prob s).2))
  | @mix n p valid a b ha hb =>
    rw [expected]
    calc
      _ ≤ p * value m n s + (1 - p) * value m n s :=
        add_le_add (mul_le_mul_of_nonneg_left (ha s) valid.1)
          (mul_le_mul_of_nonneg_left (hb s) (sub_nonneg.mpr valid.2))
      _ = value m n s := by rw [← add_mul, add_comm p, sub_add_cancel, one_mul]

/-- A deterministic witness, exercising on ties. -/
def optimal : (n : ℕ) → S → Strategy n
  | 0, _ => .exercise
  | n + 1, s =>
    if step m s (value m n (m.up s)) (value m n (m.down s)) ≤ m.payoff s then
      .exercise
    else
      .wait (optimal n (m.up s)) (optimal n (m.down s))

theorem attain (n : ℕ) (s : S) : expected m (optimal m n s) s = value m n s := by
  induction n generalizing s with
  | zero => rfl
  | succ n ih =>
    rw [optimal, value, max_def']
    split <;> simp only [expected, ih]

end

end ResearchLab.Decision.Exercise
