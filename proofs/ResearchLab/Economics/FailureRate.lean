import Mathlib.Algebra.Order.Field.Basic
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! An event is nested within a decline. A conditional failure rate can rise
or fall separately from the overall share of products affected. -/
namespace ResearchLab.FailureRate

/-- x and y are shares of products with a large decline. f and g are the
shares failing to replace half, conditional on the decline. The midpoint
split gives each factor half the interaction. -/
theorem split (x y f g : ℚ) :
    y*g - x*f = (y-x)*(f+g)/2 + (g-f)*(x+y)/2 := by ring

theorem product (high shock joint : ℚ) (positive : 0 < shock) :
    (shock/high)*(joint/shock) = joint/high := by
  rw [div_mul_div_comm, mul_comm high, mul_div_mul_left _ _ (ne_of_gt positive)]

/-- A decrease in conditional failure need not mean fewer affected products. -/
theorem reversal (x y f g : ℚ) (xpos : 0 < x) (gpos : 0 < g) :
    x*f < y*g ↔ f/g < y/x := by
  rw [div_lt_div_iff₀ gpos xpos]
  rw [mul_comm x]

/-- Even with all unmeasured observations allocated adversarially, can the
incidence in the current period be ranked strictly above an earlier one?
The denominators are *all* selected lines in their respective periods. -/
theorem rank (a b now past missingNow missingPast : ℕ) :
    (∀ i j : ℕ, i ≤ missingNow → j ≤ missingPast → (b+j)*now < (a+i)*past)
    ↔ (b+missingPast)*now < a*past := by
  constructor
  · intro h
    simpa using h 0 missingPast (Nat.zero_le _) le_rfl
  · intro h i j _ hj
    have l := Nat.mul_le_mul_right now (Nat.add_le_add_left hj b)
    have r := Nat.mul_le_mul_right past (Nat.le_add_right a i)
    exact lt_of_le_of_lt l (lt_of_lt_of_le h r)

/-- Capped retention is measured against a physical requirement. A line
with a large decline and less than half offset has a strict lower bound
on its total shortfall. The sharp bound at the 25% and 30% screens is
3/80 of the order, which is below the 10% screen in the value test. -/
theorem floor (total c loss deficit : ℤ)
    (share : total ≤ 4*c) (shock : 3*c ≤ 10*loss) (miss : loss < 2*deficit) :
    3*total < 80*deficit := by omega

/-- The two events describe different populations, even for the same
order and supplier mix. These integers are examples. -/
theorem below_tenth_possible :
    ∃ t c loss gap : ℤ, 0 < t ∧ t = 4*c ∧ 3*c = 10*loss ∧
      loss < 2*gap ∧ 10*gap < t ∧ 0 < loss-gap := by
  exact ⟨400, 100, 30, 16, by decide⟩

end ResearchLab.FailureRate
