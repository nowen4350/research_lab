import Mathlib.Data.Real.Basic
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Two observations of the same partial month. Each route has its own
in-window share. Bound year-to-year drift and within-year dispersion separately. -/
namespace ResearchLab.CalendarFlow

variable {ι : Type*}

def Within (s : Finset ι) (x : ι → ℝ) (h : ℝ) : Prop :=
  ∃ l, 0 ≤ l ∧ ∀ i ∈ s, l ≤ x i ∧ x i ≤ l + h ∧ x i ≤ 1

def Allowed (s : Finset ι) (x y : ι → ℝ) (d h : ℝ) : Prop :=
  Within s x h ∧ Within s y h ∧
    ∀ i ∈ s, x i ≤ y i + d ∧ y i ≤ x i + d

private theorem route (a b x y t r d : ℝ)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (drift : x ≤ y+d)
    (left : t ≤ y) (right : x ≤ t+r+d) :
    a*(1-d-r-t) + b*t + min a b*r ≤ a*(1-x) + b*y := by
  rcases le_total a b with le | le
  · rw [min_eq_left le]
    nlinarith [mul_le_mul_of_nonneg_left drift ha,
      mul_le_mul_of_nonneg_left left (sub_nonneg.mpr le)]
  · rw [min_eq_right le]
    nlinarith [mul_le_mul_of_nonneg_left drift hb,
      mul_le_mul_of_nonneg_left right (sub_nonneg.mpr le)]

/-- Matched tonnes under a common calendar minus the part of that match
that disappears when individual routes can run on different schedules. -/
noncomputable def retained (s : Finset ι) (a b : ι → ℝ) (d h : ℝ) : ℝ :=
  (1-d-min h (1-d)) * min (∑ i ∈ s, a i) (∑ i ∈ s, b i) +
    min h (1-d) * ∑ i ∈ s, min (a i) (b i)

/-- A lower bound on the change in the partial month. Add the change
in fully observed months once. Swapping old and new gives the upper bound. -/
theorem lower (s : Finset ι) (a b x y : ι → ℝ) (d h : ℝ)
    (ha : ∀ i ∈ s, 0 ≤ a i) (hb : ∀ i ∈ s, 0 ≤ b i)
    (ok : Allowed s x y d h) :
    retained s a b d h - (∑ i ∈ s, a i) ≤ ∑ i ∈ s, (b i * y i - a i * x i) := by
  obtain ⟨⟨_, _, ux⟩, ⟨v, hv, vy⟩, slip⟩ := ok
  let r := min h (1-d)
  let t := min v (1-d-r)
  have hr : r ≤ 1-d := min_le_right _ _
  have ht : 0 ≤ t := le_min hv (by linarith)
  have bound : t ≤ 1-d-r := min_le_right _ _
  have rows : ∀ i ∈ s, a i * (1-d-r-t) + b i * t + min (a i) (b i) * r ≤
      a i * (1-x i) + b i * y i := by
    intro i hi
    obtain ⟨left, right, _⟩ := vy i hi
    have dx := (slip i hi).1
    apply route _ _ _ _ _ _ _ (ha i hi) (hb i hi) dx ((min_le_left v _).trans left)
    rcases le_total (1-d-r) v with last | first
    · rw [min_eq_right last]
      linarith [(ux i hi).2.2]
    · rw [min_eq_left first]
      rcases le_total h (1-d) with small | large
      · have : r = h := min_eq_left small
        linarith
      · have : r = 1-d := min_eq_right large
        linarith [(ux i hi).2.2]
  have sums := Finset.sum_le_sum rows
  simp only [show ∀ i, a i * (1-x i) = a i - a i*x i by intro i; ring,
    Finset.sum_add_distrib, Finset.sum_sub_distrib, ← Finset.sum_mul] at sums
  have f := mul_le_mul_of_nonneg_right
    (min_le_left (∑ i ∈ s, a i) (∑ i ∈ s, b i)) (sub_nonneg.mpr bound)
  have g := mul_le_mul_of_nonneg_right
    (min_le_right (∑ i ∈ s, a i) (∑ i ∈ s, b i)) ht
  change (1-d-r) * min _ _ + r * _ - _ ≤ _
  rw [Finset.sum_sub_distrib]
  linarith

/-- An adversary needs only two calendars in each year to attain the lower
bound, even when there are arbitrarily many routes. -/
theorem attained (s : Finset ι) (a b : ι → ℝ) (d h : ℝ)
    (hd : 0 ≤ d) (hd' : d ≤ 1) (hh : 0 ≤ h) :
    ∃ x y, Allowed s x y d h ∧
      ∑ i ∈ s, (b i * y i - a i * x i) = retained s a b d h - ∑ i ∈ s, a i := by
  let r := min h (1-d)
  have hr : 0 ≤ r := le_min hh (by linarith)
  have hr' : r ≤ h := min_le_left _ _
  have hr'' : r ≤ 1-d := min_le_right _ _
  let A := ∑ i ∈ s, a i
  let B := ∑ i ∈ s, b i
  let t : ℝ := if A ≤ B then 0 else 1-d-r
  have ht : 0 ≤ t ∧ t ≤ 1-d-r := by
    unfold t
    split <;> constructor <;> linarith
  let y (i : ι) := if a i ≤ b i then t else t+r
  let x (i : ι) := y i + d
  have rng (i : ι) : t ≤ y i ∧ y i ≤ t+r := by
    unfold y
    split <;> constructor <;> linarith
  refine ⟨x, y, ⟨⟨t+d, by linarith, ?_⟩, ⟨t, ht.1, ?_⟩, ?_⟩, ?_⟩
  · intro i _
    unfold x
    obtain ⟨l,u⟩ := rng i
    constructor
    · linarith
    · constructor <;> linarith
  · intro i _
    obtain ⟨l,u⟩ := rng i
    exact ⟨l, by linarith, by linarith⟩
  · intro i _
    unfold x
    exact ⟨le_rfl, by linarith⟩
  · have row : ∀ i ∈ s, b i*y i - a i*x i =
        a i * (1-d-r-t) + b i * t + min (a i) (b i)*r - a i := by
      intro i _
      unfold x y
      split
      · rename_i le
        rw [min_eq_left le]
        ring
      · rename_i nle
        rw [min_eq_right (le_of_not_ge nle)]
        ring
    rw [Finset.sum_congr rfl row, Finset.sum_sub_distrib, Finset.sum_add_distrib,
        Finset.sum_add_distrib, ← Finset.sum_mul, ← Finset.sum_mul, ← Finset.sum_mul]
    change A * (1-d-r-t) + B*t + _ * r - A = (1-d-r)*min A B + r*_ - A
    unfold t
    split
    · rename_i le
      rw [min_eq_left le]
      ring
    · rename_i nle
      rw [min_eq_right (le_of_not_ge nle)]
      ring

end ResearchLab.CalendarFlow
