import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset

/-! A missing parent record carries the same label to every child.
    Count parents once and count how many child observations they cover. -/

namespace ResearchLab.BundledCounts
open Finset

variable {ι : Type*} [DecidableEq ι]
variable (w : ι → ℕ) (u s : Finset ι) (q : ℕ)

/-- Sufficient optimality condition comparing two selections of
    unequal size. All weights are nonnegative counts. -/
theorem exchange (n : s.card ≤ u.card)
    (lo : ∀ i ∈ s \ u, w i ≤ q)
    (hi : ∀ i ∈ u \ s, q ≤ w i) :
    ∑ i ∈ s, w i ≤ ∑ i ∈ u, w i := by
  have left := card_sdiff_add_card_inter s u
  have right := card_sdiff_add_card_inter u s
  rw [inter_comm u] at right
  have less : (s \ u).card ≤ (u \ s).card := by omega
  have small : (∑ i ∈ s \ u, w i) ≤ (s \ u).card*q := by
    simpa using sum_le_sum (s := s \ u) lo
  have big : (u \ s).card*q ≤ ∑ i ∈ u \ s, w i := by
    simpa using sum_le_sum (s := u \ s) hi
  have net := small.trans ((Nat.mul_le_mul_right q less).trans big)
  have a := sum_sdiff (f := w) (inter_subset_left (s₁ := s) (s₂ := u))
  have b := sum_sdiff (f := w) (inter_subset_right (s₁ := s) (s₂ := u))
  simp only [sdiff_inter_self_left,sdiff_inter_self_right] at a b
  omega

/-- Does some assignment of at most s.card positive labels reach
    the target? S is a top block, allowing ties at its boundary. -/
theorem possible (target : ℕ) (sub : s ⊆ u)
    (inside : ∀ i ∈ s, q ≤ w i)
    (outside : ∀ i ∈ u \ s, w i ≤ q) :
    (∃ t ⊆ u, t.card ≤ s.card ∧ target ≤ ∑ i ∈ t, w i) ↔
    target ≤ ∑ i ∈ s, w i := by
  constructor
  · rintro ⟨t,inc,n,h⟩
    apply h.trans (exchange w s t q n ?_ ?_)
    · exact fun i hi => outside i (mem_sdiff.mpr ⟨inc (mem_sdiff.mp hi).1,(mem_sdiff.mp hi).2⟩)
    · exact fun i hi => inside i (mem_sdiff.mp hi).1
  · exact fun h => ⟨s,sub,le_rfl,h⟩

/-- Does every assignment of at least s.card positive labels reach the
    target? S is a bottom block. Neither test assumes random missingness. -/
theorem forced (target : ℕ) (sub : s ⊆ u)
    (inside : ∀ i ∈ s, w i ≤ q)
    (outside : ∀ i ∈ u \ s, q ≤ w i) :
    (∀ t ⊆ u, s.card ≤ t.card → target ≤ ∑ i ∈ t, w i) ↔
    target ≤ ∑ i ∈ s, w i := by
  constructor
  · exact fun all => all s sub le_rfl
  · intro h t inc n
    apply h.trans (exchange w t s q n ?_ ?_)
    · exact fun i hi => inside i (mem_sdiff.mp hi).1
    · exact fun i hi => outside i (mem_sdiff.mpr ⟨inc (mem_sdiff.mp hi).1,(mem_sdiff.mp hi).2⟩)

theorem majority (parents known assigned : ℕ) :
    parents < 2 * (known+assigned) ↔ parents/2 + 1 - known ≤ assigned := by
  omega

end ResearchLab.BundledCounts
