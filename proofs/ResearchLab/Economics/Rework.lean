import Mathlib.Data.Finset.Card

/-! Bound distinct completed units when a subset must pass a second check.
The underlying population is fixed. Changing which units count as complete
is a new measurement and need not preserve monotonicity. -/

namespace ResearchLab.Rework

/-- Initial completions outside the affected subset and successful rechecks
inside it are disjoint. -/
theorem recover {α : Type*} [DecidableEq α] (initial affected fixed : Finset α)
    (inside : fixed ⊆ affected) :
    ((initial \ affected) ∪ fixed).card + (initial ∩ affected).card =
      initial.card + fixed.card := by
  have dis : Disjoint (initial \ affected) fixed := by
    rw [Finset.disjoint_left]
    exact fun _ hi hf => (Finset.mem_sdiff.mp hi).2 (inside hf)
  rw [Finset.card_union_of_disjoint dis]
  have h := Finset.card_sdiff_add_card_inter initial affected
  omega

/-- If every second-check unit remains recorded as initially completed,
its net effect is to remove the outstanding rechecks. -/
theorem contained {α : Type*} [DecidableEq α] (initial affected fixed : Finset α)
    (inside : fixed ⊆ affected) (recorded : affected ⊆ initial) :
    ((initial \ affected) ∪ fixed).card = initial.card - affected.card + fixed.card := by
  have h := recover initial affected fixed inside
  rw [Finset.inter_eq_right.mpr recorded] at h
  have le := Finset.card_le_card recorded
  omega

/-- Four cells classified by initial completion and need for recheck.
The count of successful rechecks can be split between two affected cells. -/
def Table (n c s f x : Nat) : Prop :=
  ∃ outside both only neither a b : Nat,
    outside + both + only + neither = n ∧
    outside + both = c ∧ both + only = s ∧
    a ≤ both ∧ b ≤ only ∧ a + b = f ∧ outside + f = x

/-- Exact integer range without a crosswalk. Any number in the interval
has a nonnegative cell table with the required margins. -/
theorem range (n c s f x : Nat) (hc : c ≤ n) (hs : s ≤ n) (hf : f ≤ s) :
    Table n c s f x ↔ c-s+f ≤ x ∧ x ≤ min c (n-s)+f := by
  constructor
  · rintro ⟨outside,both,only,neither,a,b,h,hc,hs,ha,hb,hf,rfl⟩
    omega
  · intro h
    let outside := x-f
    let both := c-outside
    let only := s-both
    let a := min both f
    refine ⟨outside,both,only,n-(outside+s),a,f-a,?_⟩
    dsimp [a,only,both,outside]
    omega

/-- Every actual assignment of units obeys the same bounds. -/
theorem bounds {α : Type*} [DecidableEq α] (population initial affected fixed : Finset α)
    (start : initial ⊆ population) (subset : affected ⊆ population) (inside : fixed ⊆ affected) :
    initial.card - affected.card + fixed.card ≤ ((initial \ affected) ∪ fixed).card ∧
    ((initial \ affected) ∪ fixed).card ≤
      min initial.card (population.card-affected.card) + fixed.card := by
  have h := recover initial affected fixed inside
  have cap := Finset.card_le_card (Finset.union_subset start subset)
  have count := Finset.card_union_add_card_inter initial affected
  have valid := Finset.card_le_card (Finset.inter_subset_left (s₁ := initial) (s₂ := affected))
  have small := Finset.card_le_card (Finset.inter_subset_right (s₁ := initial) (s₂ := affected))
  omega

/-- If a later list is subject to a rate cap, how many earlier units
must be missing from it? No nesting or shared denominator is assumed. -/
theorem absent {α : Type*} [DecidableEq α] (early late : Finset α)
    (scale rate n : Nat) (cap : scale * late.card ≤ rate * n) :
    scale * early.card ≤ scale * (early \ late).card + rate * n := by
  have sub := Finset.card_le_card (Finset.inter_subset_right (s₁ := early) (s₂ := late))
  calc
    _ = scale * ((early \ late).card + (early ∩ late).card) := by
      rw [Finset.card_sdiff_add_card_inter]
    _ ≤ _ := by
      rw [Nat.mul_add]
      exact Nat.add_le_add_left ((Nat.mul_le_mul_left scale sub).trans cap) _

end ResearchLab.Rework
