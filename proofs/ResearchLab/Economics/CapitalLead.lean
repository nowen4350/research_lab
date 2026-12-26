import ResearchLab.Economics.StageShare

/-! Common software throughput per team and fixed compatible equipment per
team. Perfectly divisible work within each team, discrete accepted units.
Each site has its own orders. No demand, price or ownership inference. -/
namespace ResearchLab.CapitalLead

/-- a teams, x physical slots per team and s sets of work instructions per team. -/
def run (a x s : ℕ) := a * min x s

theorem route (a x s : ℕ) :
    run a x s = StageShare.deliver ⟨a*x, 0, a*x, a*s⟩ := by
  simp only [run,StageShare.deliver,Nat.add_zero,← min_assoc,min_self]
  cases le_total x s with
  | inl h => rw [min_eq_left h,min_eq_left (Nat.mul_le_mul_left _ h)]
  | inr h => rw [min_eq_right h,min_eq_right (Nat.mul_le_mul_left _ h)]

theorem relative (x y s t : ℕ) (hy : 0 < y) (hs : 0 < s) (ht : s < t) :
    min x s * min y t < min x t * min y s ↔ s < x ∧ y < t ∧ y < x := by
  by_cases hx : x ≤ s
  · rw [min_eq_left hx,min_eq_left (le_trans hx ht.le)]
    have z := Nat.mul_le_mul_left x (min_le_min_left y ht.le)
    omega
  rw [min_eq_right (by omega : s ≤ x)]
  by_cases h : y ≤ s
  · rw [min_eq_left h,min_eq_left (le_trans h ht.le), Nat.mul_lt_mul_right hy]
    omega
  rw [min_eq_right (by omega : s ≤ y),Nat.mul_comm s, Nat.mul_lt_mul_right hs]
  omega

/-- At fixed equipment, scale cancels. The first site must have spare
slots at the old rate and more per team than the second. The second must
be constrained at the new rate. There is no strict gain at either tie. -/
theorem share_iff (a b x y s t : ℕ) (ha : 0 < a) (hb : 0 < b) (hy : 0 < y)
    (hs : 0 < s) (ht : s < t) :
    run a x s * run b y t < run a x t * run b y s ↔ s < x ∧ y < t ∧ y < x := by
  simp only [run]
  rw [mul_mul_mul_comm a _ b, mul_mul_mul_comm a (min x t) b,
    Nat.mul_lt_mul_left (Nat.mul_pos ha hb)]
  exact relative _ _ _ _ hy hs ht

/-- To lower the first site's share, the other needs strictly more than
a floor. This version allows arbitrary new lines and dates. -/
theorem overtake (a b after cap plans : ℕ) (ha : 0 < a) :
    after * b < a * min cap plans ↔
    after * b / a < cap ∧ after * b / a < plans := by
  have h : min cap plans ≤ after * b / a ↔ min cap plans * a ≤ after * b :=
    Nat.le_div_iff_mul_le ha
  rw [Nat.mul_comm a]
  omega

/-- Simple margin accounting. Incumbent profit rises exactly when
the new units' contribution covers the margin lost on old sales and
the additional fixed charge. Both charges may be negative. -/
theorem operating (base extra oldMargin newMargin oldFee newFee : ℤ) :
    base * oldMargin - oldFee < (base + extra) * newMargin - newFee ↔
    base * (oldMargin - newMargin) + (newFee - oldFee) < extra * newMargin := by
  rw [add_mul,mul_sub]
  omega

/-- If different shares of two plants' earnings accrue to one owner,
the plant ranking does not by itself settle the owner's gain. -/
theorem owner (ownA ownB profitA profitB newA newB : ℤ) :
    ownA * profitA + ownB * profitB < ownA * newA + ownB * newB ↔
    0 < ownA * (newA - profitA) + ownB * (newB - profitB) := by
  rw [mul_sub,mul_sub]
  omega

end ResearchLab.CapitalLead
