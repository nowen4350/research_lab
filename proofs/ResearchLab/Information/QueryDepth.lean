import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Finset.Max
import Mathlib.Algebra.BigOperators.Ring.Finset

/-!
Worst-case audit of a sum of weighted binary answers. Offset p includes
the least possible contribution of every unread answer. Reading i either
leaves p unchanged or adds w i. Both branches must work. A reply is fixed
when first read, so any path is consistent with a single initial table.
-/

namespace ResearchLab.QueryDepth

open Finset
variable {ι : Type} [DecidableEq ι]

/-- A decision tree certifying the strict sign in at most k queries.
Nonnegative weights and unrestricted completions make the two endpoint
tests necessary and sufficient for stopping. -/
inductive Can (w : ι → ℤ) : Finset ι → ℤ → ℕ → Prop where
  | stop {s p k} (h : 0 < p ∨ p + ∑ j ∈ s, w j ≤ 0) : Can w s p k
  | ask {s p k i} (mem : i ∈ s)
      (no : Can w (s.erase i) p k)
      (yes : Can w (s.erase i) (p + w i) k) : Can w s p (k + 1)

/-- One of the lightest answers can break a tie or cross zero. -/
def Pivot (w : ι → ℤ) (s : Finset ι) (p : ℤ) : Prop :=
  ∃ i ∈ s, (∀ j ∈ s, w i ≤ w j) ∧
    ∃ t ⊆ s.erase i, p + ∑ j ∈ t, w j ≤ 0 ∧ 0 < p + (∑ j ∈ t, w j) + w i

variable {w : ι → ℤ} {s : Finset ι} {p : ℤ}

private theorem must_ask (h : Pivot w s p) :
    ¬ (0 < p ∨ p + ∑ j ∈ s, w j ≤ 0) := by
  obtain ⟨i, hi, least, t, sub, lo, up⟩ := h
  have pos : ∀ j ∈ s, 0 ≤ w j := by
    intro j hj
    have := least j hj
    omega
  have ht := show t ⊆ s from sub.trans (erase_subset _ _)
  have a : 0 ≤ ∑ j ∈ t, w j := sum_nonneg (fun j hj => pos j (ht hj))
  have b : ∑ j ∈ t, w j ≤ ∑ j ∈ s.erase i, w j :=
    sum_le_sum_of_subset_of_nonneg sub (fun j hj _ => pos j (mem_of_mem_erase hj))
  have := sum_erase_add _ w hi
  omega

/-- After any query some reply keeps a smallest remaining weight pivotal.
If the queried item itself is the witness, exchange its role with that
of the next smallest. -/
private theorem keep (h : Pivot w s p) (q : ι) (rest : (s.erase q).Nonempty) :
    Pivot w (s.erase q) p ∨ Pivot w (s.erase q) (p + w q) := by
  obtain ⟨i, hi, least, t, sub, lo, up⟩ := h
  by_cases e : i = q
  · subst i
    obtain ⟨j, hj, small⟩ := (s.erase q).exists_min_image w rest
    have cmp := least j (mem_of_mem_erase hj)
    by_cases hit : j ∈ t
    · right
      refine ⟨j, hj, small, t.erase j, erase_subset_erase _ sub, ?_, ?_⟩ <;>
        have := sum_erase_add t w hit <;> omega
    · left
      exact ⟨j, hj, small, t, subset_erase.mpr ⟨sub, hit⟩, lo, by omega⟩
  · have still := mem_erase.mpr ⟨e, hi⟩
    have next : ∀ j ∈ s.erase q, w i ≤ w j := fun j hj => least j (mem_of_mem_erase hj)
    have rem : t.erase q ⊆ (s.erase q).erase i := by
      rw [erase_right_comm]
      exact erase_subset_erase _ sub
    by_cases hit : q ∈ t
    · right
      refine ⟨i, still, next, t.erase q, rem, ?_, ?_⟩ <;>
        have := sum_erase_add t w hit <;> omega
    · left
      rw [erase_eq_of_notMem hit] at rem
      exact ⟨i, still, next, t, rem, lo, up⟩

/-- Even a fully adaptive audit has a path reading every answer. -/
theorem worst_case {k : ℕ} (tree : Can w s p k) (h : Pivot w s p) : s.card ≤ k := by
  induction tree with
  | stop hstop => exact (must_ask h hstop).elim
  | @ask s p k i hi _ _ ih0 ih1 =>
    by_cases ha : (s.erase i).Nonempty
    · have bound : (s.erase i).card ≤ k := (keep h i ha).elim ih0 ih1
      have := card_erase_add_one hi
      omega
    · have := card_erase_add_one hi
      rw [not_nonempty_iff_eq_empty.mp ha, card_empty] at this
      omega

/-- Reading once per item always suffices. -/
theorem all (w : ι → ℤ) (s : Finset ι) (p : ℤ) : Can w s p s.card := by
  induction s using Finset.induction_on generalizing p with
  | empty => exact .stop (by simp only [sum_empty]; omega)
  | @insert i s hi ih =>
    rw [card_insert_of_notMem hi]
    apply Can.ask (mem_insert_self i s) <;> rw [erase_insert hi] <;> exact ih _

omit [DecidableEq ι] in
/-- Counts need no row identifiers in the reply. Two binary answer
tables giving the same count cannot differ in score by more than this
sum of absolute deviations from *any* center. -/
theorem count_bound (s : Finset ι) (c : ι → ℤ) (a : ℤ) (x y : ι → ℤ)
    (bx : ∀ i ∈ s, x i = 0 ∨ x i = 1) (by' : ∀ i ∈ s, y i = 0 ∨ y i = 1)
    (same : ∑ i ∈ s, x i = ∑ i ∈ s, y i) :
    (∑ i ∈ s, c i * x i) - (∑ i ∈ s, c i * y i) ≤ ∑ i ∈ s, |c i - a| := by
  have hz : (∑ i ∈ s, a * (x i - y i)) = 0 := by
    rw [← mul_sum, sum_sub_distrib, same, sub_self, mul_zero]
  rw [← sub_zero ((∑ i ∈ s, c i * x i) - (∑ i ∈ s, c i * y i)),
      ← hz, ← sum_sub_distrib, ← sum_sub_distrib]
  apply sum_le_sum
  intro i hi
  have h₁ := le_abs_self (c i - a)
  have h₂ := neg_le_abs (c i - a)
  have h₃ := abs_nonneg (c i - a)
  rcases bx i hi with h|h <;> rcases by' i hi with g|g <;>
    simp only [h, g, mul_one, mul_zero, zero_sub, sub_zero, mul_neg, sub_self] <;> omega

/-- Width saved by reporting a group's count, evaluated at a median. -/
def saving (s : Finset ι) (c : ι → ℤ) (a : ℤ) : ℤ :=
  ∑ i ∈ s, (|c i| - |c i - a|)

omit [DecidableEq ι] in
private theorem cap (s : Finset ι) (c : ι → ℤ) (a : ℤ) (pos : 0 ≤ a) :
    saving s c a ≤ ∑ i ∈ s, max (c i) 0 := by
  apply sum_le_sum
  intro i _
  by_cases hi : 0 ≤ c i
  · rw [abs_of_nonneg hi, max_eq_left hi]
    have := abs_nonneg (c i - a)
    omega
  · rw [abs_of_nonpos (by omega : c i ≤ 0), max_eq_right (by omega : c i ≤ 0),
        abs_of_nonpos (by omega : c i - a ≤ 0)]
    omega

omit [DecidableEq ι] in
private theorem flip (s : Finset ι) (c : ι → ℤ) (a : ℤ) :
    saving s (fun i => -c i) (-a) = saving s c a := by
  unfold saving
  apply sum_congr rfl
  intro i _
  rw [abs_neg, neg_sub_neg, abs_sub_comm]

private theorem one_side (s t u : Finset ι) (c : ι → ℤ) (a b k : ℤ)
    (inside : t ∪ u ⊆ s) (separate : Disjoint t u)
    (mass : ∑ i ∈ s, max (c i) 0 ≤ 2 * k) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    min (saving t c a) (saving u c b) ≤ k := by
  have h := sum_le_sum_of_subset_of_nonneg inside
    (f := fun i => max (c i) 0) (fun _ _ _ => le_max_right _ _)
  rw [sum_union separate] at h
  have := cap t c a ha
  have := cap u c b hb
  omega

/-- An analyst commits to two disjoint count requests. A holder may
withhold either. Given the best single gains at nonnegative and
nonpositive centers and a mass check, no design guarantees more than
the weaker of those gains. Attainment requires a disjoint pair. -/
theorem refusal {s t u : Finset ι} (c : ι → ℤ) (a b p n : ℤ)
    (inside : t ∪ u ⊆ s) (separate : Disjoint t u)
    (positive : ∀ r ⊆ s, ∀ z ≥ 0, saving r c z ≤ p)
    (negative : ∀ r ⊆ s, ∀ z ≤ 0, saving r c z ≤ n)
    (pm : ∑ i ∈ s, max (c i) 0 ≤ 2 * min p n)
    (nm : ∑ i ∈ s, max (-c i) 0 ≤ 2 * min p n) :
    min (saving t c a) (saving u c b) ≤ min p n := by
  have ht : t ⊆ s := (subset_union_left (s₁ := t) (s₂ := u)).trans inside
  have hu : u ⊆ s := (subset_union_right (s₁ := t) (s₂ := u)).trans inside
  rcases le_total 0 a with ha|ha <;> rcases le_total 0 b with hb|hb
  · exact one_side s t u c a b _ inside separate pm ha hb
  · exact min_le_min (positive t ht a ha) (negative u hu b hb)
  · rw [min_comm (saving t c a)]
    exact min_le_min (positive u hu b hb) (negative t ht a ha)
  · have h := one_side s t u (fun i => -c i) (-a) (-b) _ inside separate nm
      (by omega) (by omega)
    rwa [flip, flip] at h

end ResearchLab.QueryDepth
