import ResearchLab.Economics.Exposure

/-! One homogeneous material, one period and two classes of customers.
    Production potential is distinct from accepted capacity. Check the
    annual assumption against timing and quality before using these results. -/

namespace ResearchLab.Claimants

open Exposure

/-- A singled-out buyer needs d units, all other buyers e.
    Capacities a and b come from two disjoint pools. At least r units
    from b are already committed to others. How much of d must use a? -/
def Market (a b d e r x : ℕ) : Prop :=
  ∃ y u v, x+u=d ∧ y+v=e ∧ x+y≤a ∧ u+v≤b ∧ r≤v

variable (a b d e r x : ℕ)

/-- After checking total capacity, the sole effect of the reservation
    on this buyer is to remove r units from b. -/
theorem reduce :
    Market a b d e r x ↔
    d+e ≤ a+b ∧ r ≤ e ∧ r ≤ b ∧ Fits a (b-r) d x := by
  rw [Exposure.interval]
  constructor
  · rintro ⟨y,u,v,h⟩
    omega
  · intro h
    exact ⟨e-min e (b-(d-x)),d-x,min e (b-(d-x)),by omega⟩

theorem sharp (total : d+e ≤ a+b) (promised : r ≤ e) (covered : r ≤ b) :
    Market a b d e r x ↔ d+r-b ≤ x ∧ x ≤ min d a := by
  rw [reduce,Exposure.interval]
  omega

theorem feasible :
    (∃ q, Market a b d e r q) ↔ d+e ≤ a+b ∧ r ≤ e ∧ r ≤ b := by
  constructor
  · rintro ⟨q,hq⟩
    rw [reduce] at hq
    exact ⟨hq.1,hq.2.1,hq.2.2.1⟩
  · rintro ⟨t,p,c⟩
    exact ⟨d+r-b,(sharp a b d e r _ t p c).mpr (by omega)⟩

/-- The global extent of substitution can bind without any one named
    customer being forced to buy from the leading source. -/
theorem forced (ok : ∃ q, Market a b d e r q) :
    (∀ q, Market a b d e r q → 0 < q) ↔ b < d+r := by
  obtain ⟨t,p,c⟩ := (feasible ..).mp ok
  simp only [sharp a b d e r _ t p c]
  constructor
  · intro h
    have := h (d+r-b) (by omega)
    omega
  · intro _ _ _
    omega

/-- A feasible allocation attaining the upper value for b makes the
    bound exact even if realizations below that value are uncertain. -/
theorem optimistic (high : ℕ) (ok : ∃ q, Market a high d e r q) :
    (∀ z ≤ high, ∀ q, Market a z d e r q → 0 < q) ↔ high < d+r := by
  constructor
  · intro all
    exact (forced _ _ _ _ _ ok).mp (all _ le_rfl)
  · intro h z hz q hq
    exact (forced _ _ _ _ _ ⟨q,hq⟩).mpr (by omega) q hq

/-- The exact increase in a fixed buyer's minimum use of a when a
    new reservation is added. Both comparisons must be feasible. -/
theorem reservation (extra : ℕ) :
    d+(r+extra)-b = d+r-b + (extra - (b-(d+r))) := by
  omega

/-- A lot of size k with an accepted fraction n/m first requires
    integer rounding. The test avoids division by that fraction. -/
theorem needed (k n m : ℕ) (hm : 0 < m) :
    d+r ≤ n*k/m ↔ (d+r)*m ≤ n*k := Nat.le_div_iff_mul_le hm

end ResearchLab.Claimants
