import Mathlib.Tactic.Linarith

/-! Capital can use free designs. Material still has to arrive, be embodied,
and eventually be released by a retiring cohort. Units are fixed within
each inequality, possibly scaled to avoid fractional rates. -/

namespace ResearchLab.CapitalInputs

/-- For a constant daily net requirement, a dated release has both a quantity
ceiling and a throughput ceiling. Check the day releases begin and the end.
Any prefix can use all earlier receipts. -/
def supplied (days due stock wait quantity rate : ℕ) : Prop :=
  ∀ d ≤ days, d * due ≤ stock + min quantity ((d - wait)*rate)

theorem two_dates (days due stock wait quantity rate : ℕ) (h : wait ≤ days) :
    supplied days due stock wait quantity rate ↔
      wait*due ≤ stock ∧ days*due ≤ stock+quantity ∧ days*due ≤ stock+(days-wait)*rate := by
  constructor
  · intro full
    have x := full wait h
    have y := full days le_rfl
    simp only [Nat.sub_self, Nat.zero_mul] at x
    omega
  · rintro ⟨start,amount,last⟩ d hd
    have endCap := (Nat.mul_le_mul_right due hd).trans amount
    by_cases early : d ≤ wait
    · have pre := (Nat.mul_le_mul_right due early).trans start
      omega
    have how : d * due ≤ stock + (d-wait)*rate := by
      rcases le_total due rate with slow|fast
      · have move := Nat.mul_le_mul_left (d-wait) slow
        have eq := congrArg (fun n => n * due) (Nat.sub_add_cancel (le_of_not_ge early))
        rw [Nat.add_mul] at eq
        omega
      · have move := Nat.mul_le_mul_left (days-d) fast
        have eq := congrArg (fun n => n * due) (Nat.sub_add_cancel hd)
        have eq' := congrArg (fun n => n * rate)
          (show days - d + (d-wait) = days-wait by omega)
        rw [Nat.add_mul] at eq eq'
        omega
    omega

/-- The same metal cannot both be recycled here and consumed at a different refinery. -/
theorem feed_floor {output mine primary secondary other worldwide used : ℕ}
    (flow : output ≤ primary + secondary + other) (mineBound : primary ≤ mine)
    (recycleBound : secondary + used ≤ worldwide) :
    output + used ≤ mine + worldwide + other := by omega

/-- Reserve as much of a fiscal-year total as possible for the earlier calendar.
This needs a common definition of the recycled material in the two accounts. -/
theorem overlap {recycled old inside : ℕ} (h : recycled ≤ old + inside) :
    recycled - old ≤ inside := by omega

/-- The mass used now is at least k times that of the retiring cohort.
An outside source may be virgin supply, stored material or scrap from other users. -/
theorem replacement {need old recovered extra k : ℕ}
    (growth : k*old ≤ need) (yieldBound : recovered ≤ old)
    (supply : need ≤ recovered + extra) :
    k*need ≤ need + k*extra := by
  have x := Nat.mul_le_mul_left k (supply.trans (Nat.add_le_add_right yieldBound _))
  rw [Nat.mul_add] at x
  omega

/-- A consistent lower factor over the whole lifetime implies the cohort premise.
The condition applies to material embodied in new output, not robot counts alone. -/
theorem lifetime (mass : ℕ → ℕ) (k start n : ℕ)
    (step : ∀ t, start ≤ t → t < start + n → k * mass t ≤ mass (t+1)) :
    k^n * mass start ≤ mass (start+n) := by
  induction n with
  | zero => simp
  | succ n ih =>
    have earlier := ih (fun t a b => step t a (by omega))
    have now := step (start+n) (by omega) (by omega)
    rw [pow_succ', Nat.mul_assoc]
    exact (Nat.mul_le_mul_left k earlier).trans now

end ResearchLab.CapitalInputs
