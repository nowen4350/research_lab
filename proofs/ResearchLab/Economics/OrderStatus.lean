import Mathlib.Data.Rat.Lemmas
import Mathlib.Tactic.Linarith

/-! Marginal order totals, acceptance, due status and commercial credit. -/

namespace ResearchLab.OrderStatus

/-- Ordered units form a two-by-two table. Timing is measured at one cutoff.
    The unknown cell counts units already due but still unaccepted. -/
def possible (ordered accepted due waiting : ℕ) : Prop :=
  ∃ matched early future : ℕ, matched + early = accepted ∧
    matched + waiting = due ∧ matched + early + waiting + future = ordered

/-- Sharp bounds on overdue acceptances. Every integer in the interval
    can occur. Early acceptance is allowed and cancelled orders excluded. -/
theorem range (ordered accepted due waiting : ℕ)
    (a : accepted ≤ ordered) (d : due ≤ ordered) :
    possible ordered accepted due waiting ↔
      due - accepted ≤ waiting ∧ waiting ≤ min (ordered - accepted) due := by
  constructor
  · rintro ⟨matched,early,future,h,g,t⟩
    omega
  · intro h
    exact ⟨due-waiting, accepted-(due-waiting), ordered-accepted-waiting,
      by omega, by omega, by omega⟩

/-- If due quantities are not known, even the sharp lower bound collapses. -/
theorem unknown (ordered accepted waiting : ℕ) (a : accepted ≤ ordered) :
    (∃ due, due ≤ ordered ∧ possible ordered accepted due waiting) ↔
      waiting ≤ ordered - accepted := by
  constructor
  · rintro ⟨due,d,p⟩
    exact ((range _ _ _ _ a d).mp p).2.trans (min_le_left ..)
  · intro h
    have d : accepted + waiting ≤ ordered := by omega
    exact ⟨_, d, (range _ _ _ _ a d).mpr (by omega)⟩

/-- A mixed processing target bounds the number of new units, with a
    sharp inverse if each completed unit belongs to exactly one category. -/
theorem mixture (total lo hi fresh : ℕ) (u : lo ≤ total) :
    (∃ renew, lo ≤ renew ∧ renew ≤ hi ∧ fresh + renew = total) ↔
    total-hi ≤ fresh ∧ fresh ≤ total-lo := by
  constructor
  · rintro ⟨n,l,r,h⟩
    omega
  · intro h
    exact ⟨total-fresh,by omega,by omega,by omega⟩

/-- If a commercial measure credits a fraction of physical output, this
    gives the exact new share needed to beat a previous credited amount. -/
theorem crossing (prior mass rate : ℚ) (hm : 0 < mass) :
    prior < mass * rate ↔ prior / mass < rate := by
  rw [div_lt_iff₀ hm, mul_comm mass]

/-- A decline in mass and a rise in credited units require a rise in
    the credited fraction, whenever the credit rule is multiplicative. -/
theorem reversal (old new before after : ℚ)
    (phys : new ≤ old) (g : 0 ≤ new) (b : 0 ≤ before)
    (h : old * before < new * after) : before < after := by
  exact lt_of_not_ge (fun fail => not_le.mpr h
    ((mul_le_mul_of_nonneg_left fail g).trans (mul_le_mul_of_nonneg_right phys b)))

end ResearchLab.OrderStatus
