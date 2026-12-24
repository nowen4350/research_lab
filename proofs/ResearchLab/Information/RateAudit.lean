import Std.Tactic

namespace ResearchLab.RateAudit

/-- At most k adverse binary recodings in two fixed, disjoint groups.
The first starts with a successes among n rows and the second b among m.
Demote x in the first and promote y in the second. A tie erases the lead. -/
def CanErase (a n b m k : Nat) : Prop :=
  ∃ x y : Nat, x ≤ a ∧ b + y ≤ m ∧ x + y ≤ k ∧ (a - x) * m ≤ (b + y) * n

/-- Each edit removes at most the larger denominator from the cross product
gap. If a lead exists there are enough edits of that type to erase it. -/
theorem erase_iff {a n b m k : Nat} (ha : a ≤ n) (hb : b ≤ m) :
    CanErase a n b m k ↔ a * m ≤ b * n + k * max n m := by
  constructor
  · rintro ⟨x, y, hx, _, hbudget, hgap⟩
    have left := Nat.mul_le_mul_left x (Nat.le_max_right n m)
    have right := Nat.mul_le_mul_left y (Nat.le_max_left n m)
    have cap := Nat.mul_le_mul_right (max n m) hbudget
    rw [Nat.add_mul] at cap hgap
    have split : (a - x) * m + x * m = a * m := by
      rw [← Nat.add_mul, Nat.sub_add_cancel hx]
    omega
  · intro h
    by_cases hn : m ≤ n
    · rw [show max n m = n by omega] at h
      by_cases room : b + k ≤ m
      · refine ⟨0, k, by omega, room, by omega, ?_⟩
        rw [Nat.sub_zero, Nat.add_mul]
        exact h
      · refine ⟨0, m - b, by omega, by omega, by omega, ?_⟩
        rw [Nat.sub_zero, Nat.add_sub_of_le hb, Nat.mul_comm m n]
        exact Nat.mul_le_mul_right m ha
    · rw [show max n m = m by omega] at h
      by_cases room : k ≤ a
      · refine ⟨k, 0, room, by omega, by omega, ?_⟩
        rw [Nat.add_zero, Nat.sub_mul]
        omega
      · refine ⟨a, 0, by omega, by omega, by omega, ?_⟩
        simp

end ResearchLab.RateAudit
