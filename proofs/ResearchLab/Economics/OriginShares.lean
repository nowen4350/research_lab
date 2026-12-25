import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Int.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Effective number of recorded origins using the physical quantities of
one product from outside a focal origin. No ownership inference. -/
namespace ResearchLab.OriginShares

variable {I : Type*} (s : Finset I) (x : I → ℤ)

def total := ∑ i ∈ s, x i
def squares := ∑ i ∈ s, x i * x i

/-- With a positive total this is exactly the test for HHI ≥ 1/2.
No supply is its own category. -/
def concentrated : Prop := 0 < total s x ∧ total s x * total s x ≤ 2 * squares s x

theorem half (h : concentrated s x) (hx : ∀ i ∈ s, 0 ≤ x i) :
    ∃ i ∈ s, total s x ≤ 2 * x i := by
  obtain ⟨positive, bound⟩ := h
  by_contra h
  have small (i) (hi : i ∈ s) : 2 * x i ≤ total s x - 1 := by
    have : ¬ total s x ≤ 2 * x i := fun he => h ⟨i,hi,he⟩
    omega
  have less : 2 * squares s x ≤ (total s x - 1) * total s x := by
    unfold squares
    conv => rhs; arg 2; unfold total
    rw [Finset.mul_sum, Finset.mul_sum]
    apply Finset.sum_le_sum
    intro i hi
    rw [← mul_assoc]
    exact mul_le_mul_of_nonneg_right (small i hi) (hx i hi)
  linarith only [less,bound,positive]

/-- Grouping two independent records together raises the squared numerator
by twice the product of their volumes. The denominator is unchanged. -/
theorem merge (a b : ℤ) :
    (a+b)*(a+b) = a*a + b*b + 2*a*b := by ring

theorem combined (a b rest t : ℤ) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (h : t*t ≤ 2*(a*a+b*b+rest)) :
    t*t ≤ 2*((a+b)*(a+b)+rest) := by
  rw [merge]
  have h₁ := mul_nonneg ha hb
  linarith only [h,h₁]

/-- Grouping two smaller origins can cross the cut without a
single extra unit delivered. -/
theorem relabel :
    (10 : ℤ) * 10 > 2 * (5*5 + 3*3 + 2*2) ∧
    (10 : ℤ) * 10 ≤ 2 * (5*5 + (3+2)*(3+2)) := by decide

/-- Any two nonnegative quantities with positive total count as at
most two effective origins. -/
theorem two (a b : ℤ) : (a+b)*(a+b) ≤ 2*(a*a+b*b) := by
  linarith only [mul_self_nonneg (a-b)]

end ResearchLab.OriginShares
