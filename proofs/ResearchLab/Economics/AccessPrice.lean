import ResearchLab.Economics.Bilateral

/-! One seller controls a necessary input for one route. The alternative can
    earn its own contribution. All quotes are total transfers, in the same
    units as the buyer's contribution. The buyer accepts ties, can walk away
    for zero, and has no credit constraint on this separately settled charge. -/

namespace ResearchLab.AccessPrice
open ResearchLab.Bilateral ResearchLab.Incidence

/-- a and b are contributions before paying the focal supplier.
    Only b is available without it. The seller's avoidable cost is c. -/
noncomputable def ceiling (a b : ℝ) := a - max 0 b
noncomputable def rent (a b c : ℝ) := max 0 (ceiling a b - c)
noncomputable def buyer (b : ℝ) := max 0 b

variable (a b c price : ℝ)

theorem accepts : max 0 b ≤ a - price ↔ price ≤ ceiling a b := by
  unfold ceiling
  constructor <;> intro h <;> linarith

/-- Upper bound on *all* offers, including no sale. -/
theorem bound : payoff (ceiling a b) c price ≤ rent a b c := by
  unfold rent payoff
  split
  · exact le_trans (sub_le_sub_right (by assumption) _) (le_max_right ..)
  · exact le_max_left ..

/-- The ceiling or an unacceptable offer attains the bound. -/
theorem attained : ∃ p, payoff (ceiling a b) c p = rent a b c := by
  by_cases h : c ≤ ceiling a b
  · exact ⟨ceiling a b, by simp [payoff, rent, max_eq_right (sub_nonneg.mpr h)]⟩
  · push Not at h
    exact ⟨c, by simp [payoff, rent, not_le.mpr h, max_eq_left (sub_nonpos.mpr h.le)]⟩

theorem unique_sale (h : c < ceiling a b)
    (best : rent a b c ≤ payoff (ceiling a b) c price) : price = ceiling a b := by
  unfold rent payoff at best
  rw [max_eq_right (sub_nonneg.mpr h.le)] at best
  split at best <;> linarith

/-- With discrimination and transferable utility the buyer keeps the
    outside option. Count the transfer only once. -/
theorem account : buyer b + rent a b c = max (buyer b) (a - c) := by
  unfold buyer rent ceiling
  rw [add_max, add_zero]
  congr 1
  ring

theorem entry (dc : ℝ) (nonnegative : 0 ≤ dc) :
    dc < rent a b c ↔ max 0 b + c + dc < a := by
  unfold rent ceiling
  rw [lt_max_iff, or_iff_right (not_lt.mpr nonnegative)]
  constructor <;> intro h <;> linarith

/-- A positive incumbent rent rises exactly if the incumbent's contribution
    increases by more than the credible alternative, at fixed avoidable cost. -/
theorem capture (a' b' : ℝ) (active : c ≤ ceiling a b) :
    rent a b c < rent a' b' c ↔ buyer b' - buyer b < a' - a := by
  rw [entry a' b' c (rent a b c) (le_max_left ..)]
  unfold buyer rent
  rw [max_eq_right (sub_nonneg.mpr active)]
  unfold ceiling
  constructor <;> intro h <;> linarith

/-- A common fixed saving passes through to the buyer when the second
    option was viable. No assumption on the viability of the first. -/
theorem portable (s : ℝ) (hb : 0 ≤ b) (hs : 0 ≤ s) :
    rent (a+s) (b+s) c = rent a b c ∧ buyer (b+s) = buyer b + s := by
  unfold rent ceiling buyer
  rw [max_eq_right hb, max_eq_right (add_nonneg hb hs)]
  have : a+s-(b+s) = a-b := by ring
  exact ⟨by rw [this], rfl⟩

/-- A new outside option can raise receipts even if the buyer never uses it.
    k is paid before quotes and is sunk on both branches. -/
theorem invest (b' k : ℝ) (h : 0 ≤ b) (h' : b ≤ b') :
    buyer b < buyer b' - k ↔ k < b' - b := by
  unfold buyer
  rw [max_eq_right h, max_eq_right (h.trans h')]
  constructor <;> intro hn <;> linarith

/-- A change in value per accepted unit accrues on the difference in
    units the two paths can deliver. Fixed costs are unchanged. -/
theorem variable_saving (q r v s f g : ℝ)
    (h : 0 ≤ r*v-g) (h' : 0 ≤ r*(v+s)-g) :
    ceiling (q*(v+s)-f) (r*(v+s)-g) - ceiling (q*v-f) (r*v-g) = (q-r)*s := by
  unfold ceiling
  rw [max_eq_right h', max_eq_right h]
  ring

/-- Add this supplier decision to the lab's dated factory. The fixed fee
    is inside the operating budget. The access charge is paid from proceeds.
    m is net contribution per accepted unit before the fee and access charge. -/
noncomputable def value (p : Project) (m : ℝ) (fee : ℕ) : ℝ :=
  m * (units p fee : ℝ) - fee

noncomputable def improvement (p : Project) (m : ℝ) : ℝ :=
  saving p + m * (min (spare p) (financed p) : ℕ)

theorem project_gain (p : Project) (m : ℝ) :
    value p m p.lower - value p m p.fee = improvement p m := by
  unfold value improvement saving
  rw [physical, Nat.cast_add]
  ring

theorem factory_switch (p q : Project) (m n : ℝ)
    (old : 0 ≤ value q n q.fee) (new : 0 ≤ value q n q.lower)
    (active : c ≤ ceiling (value p m p.fee) (value q n q.fee)) :
    rent (value p m p.fee) (value q n q.fee) c <
        rent (value p m p.lower) (value q n q.lower) c ↔
      improvement q n < improvement p m := by
  rw [capture _ _ _ _ _ active]
  unfold buyer
  rw [max_eq_right old, max_eq_right new, project_gain, project_gain]

/-- If a supplier accepts a buyer offer at cost, the buyer can keep
    the entire joint payoff and the supplier earns zero. -/
theorem buyer_offer (h : c ≤ ceiling a b) :
    a - c = buyer b + rent a b c ∧ payoff (ceiling a b) c c = 0 := by
  unfold buyer rent
  rw [max_eq_right (sub_nonneg.mpr h)]
  exact ⟨by unfold ceiling; ring, by simp [payoff,h]⟩

end ResearchLab.AccessPrice
