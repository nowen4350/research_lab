import ResearchLab.Economics.Exposure

/-!
How many units to reserve for two possible shortfalls? All units have
the same acquisition cost. One unit eligible for both specifications
can serve either order, once. Existing commitments have already been
deducted. No independence or probability assumption is needed.
-/

namespace ResearchLab.SharedReserve

open ResearchLab.Exposure

/-- Gaps a and b after existing deliveries. Up to k new units can
be qualified for both orders. Dedicated units are unrestricted.
A reserve is chosen before learning which order needs it. -/
def EitherOrder (a b k n : ℕ) : Prop :=
  ∃ x y z : ℕ, z ≤ k ∧ x + y + z ≤ n ∧ a ≤ x + z ∧ b ≤ y + z

/-- If both gaps occur, the same shared supply must be partitioned. -/
def BothOrders (a b k n : ℕ) : Prop :=
  ∃ x y z i j : ℕ, z ≤ k ∧ x + y + z ≤ n ∧ i + j ≤ z ∧ a ≤ x + i ∧ b ≤ y + j

def saved (a b k : ℕ) : ℕ := min k (min a b)

theorem either_iff (a b k n : ℕ) :
    EitherOrder a b k n ↔ a + b - saved a b k ≤ n := by
  unfold saved
  constructor
  · rintro ⟨x, y, z, _, _, _, _⟩
    omega
  · intro h
    let z := min k (min a b)
    exact ⟨a - z, b - z, z, by unfold z; omega⟩

theorem both_iff (a b k n : ℕ) :
    BothOrders a b k n ↔ a + b ≤ n := by
  constructor
  · rintro ⟨x, y, z, i, j, _, _, _, _, _⟩
    omega
  · intro h
    exact ⟨a, b, 0, 0, 0, by omega⟩

/-- Buying one more dual qualification saves a unit exactly before
either gap is fully covered by flexible stock. -/
theorem next_unit (a b k : ℕ) :
    saved a b (k+1) = saved a b k + 1 ↔ k < a ∧ k < b := by
  unfold saved
  omega

/-- The gap between a plan that covers either order and a plan
that covers both is real and has a sharp upper endpoint. -/
theorem false_cover (a b k n : ℕ) :
    EitherOrder a b k n ∧ ¬ BothOrders a b k n ↔
      a + b - saved a b k ≤ n ∧ n < a + b := by
  rw [either_iff, both_iff, not_le]

/-- An order must fit entirely inside one eligible form. Within a form
the two pools are respectively a nominated origin and all other origins.
This counts supplied units, not contained element or observed capacity. -/
def OneForm (a b c d q x : ℕ) : Prop := Fits a b q x ∨ Fits c d q x

theorem zero_possible (a b c d q : ℕ) :
    OneForm a b c d q 0 ↔ q ≤ max b d := by
  unfold OneForm
  rw [interval, interval]
  omega

/-- Include feasibility to block vacuous dependence for impossible orders. -/
theorem forced (a b c d q : ℕ) :
    (∃ x, OneForm a b c d q x) ∧ (∀ x, OneForm a b c d q x → 0 < x) ↔
      max b d < q ∧ q ≤ max (a+b) (c+d) := by
  have feasible : (∃ x, OneForm a b c d q x) ↔ q ≤ max (a+b) (c+d) := by
    unfold OneForm
    rw [exists_or, possible, possible]
    omega
  rw [feasible]
  constructor
  · rintro ⟨h, all⟩
    have small : ¬ OneForm a b c d q 0 := fun fit => by
      have := all 0 fit
      omega
    rw [zero_possible] at small
    omega
  · rintro ⟨lo, hi⟩
    refine ⟨hi, fun x hx => ?_⟩
    by_cases zero : x = 0
    · subst x
      rw [zero_possible] at hx
      omega
    · omega

end ResearchLab.SharedReserve
