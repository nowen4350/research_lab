import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.Field.Basic
import Mathlib.Data.Finset.Max
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Unit values within a product and recorded origin. Prices can vary
even within this cell. All totals have one common physical unit. -/
namespace ResearchLab.UnitValues

/-- If fewer units cost more, their average nominal value crosses an
exact inverse-volume bound. This does not isolate a within-item price. -/
theorem unit_value (q v next w : ℚ) (hq : 0 < q) (hn : 0 < next) :
    v < w ↔ q/next * (v/q) < w/next := by
  rw [div_mul_div_comm, mul_comm next q, mul_div_mul_left _ _ (ne_of_gt hq)]
  exact (div_lt_div_iff_of_pos_right hn).symm

/-- Constant item prices of 100 and 300 cents. Quantity falls from
100 to 80 and value rises from 120 to 240 dollars. -/
theorem composition :
    let bill := fun x y : ℤ => 100*x + 300*y
    80 < (90 + 10 : ℤ) ∧ bill 90 10 = 12000 ∧
      bill 0 80 = 24000 := by decide

/-- With prices freely adjusting, a single type of item generates the
same aggregate observations, even in the absence of a mix shift. -/
theorem prices :
    ∃ p q : ℤ, 0 < p ∧ p < q ∧ 100*p = 12000 ∧ 80*q = 24000 := by
  exact ⟨120,300,by decide⟩

/-- A ten-percent quantity loss with higher nominal value forces
the average value per positive measured unit above 10/9 of its level. -/
theorem sign (q v next w : ℚ) (hq : 0 < q) (hn : 0 < next)
    (hv : 0 ≤ v) (fall : 10*next ≤ 9*q) (rise : v < w) :
    10*(v/q) < 9*(w/next) := by
  rw [← mul_div_assoc, ← mul_div_assoc, div_lt_div_iff₀ hq hn]
  have hlo := mul_le_mul_of_nonneg_right fall hv
  have hhi := mul_lt_mul_of_pos_right rise hq
  linarith only [hlo, hhi]

/-- Continuing origins are valued at base unit values on current quantities.
Entrants are left at their recorded value. The excess from continuing
origins is indispensable exactly when it covers the remaining threshold. -/
theorem repricing (old fixed entry within : ℚ) :
    old < fixed + entry + within ↔ old - (fixed + entry) < within := by
  constructor <;> intro h <;> linarith

theorem required (old fixed entry within : ℚ)
    (rise : old < fixed + entry + within) (flat : fixed + entry ≤ old) : 0 < within :=
  lt_of_le_of_lt (sub_nonneg.mpr flat) ((repricing _ _ _ _).mp rise)


variable {I : Type*} (s : Finset I)

/-- v is base value, r the quantity ratio, k the ceiling on expansion.
This excludes products with no recorded quantity in the first window. -/
def clipped (v r : I → ℚ) (k : ℚ) := ∑ i ∈ s, v i * min (r i) k

theorem monotone (v r : I → ℚ) (hv : ∀ i ∈ s, 0 ≤ v i) {a b : ℚ} (h : a ≤ b) :
    clipped s v r a ≤ clipped s v r b := by
  exact Finset.sum_le_sum fun i hi =>
    mul_le_mul_of_nonneg_left (min_le_min_left _ h) (hv i hi)

theorem baseline (v r : I → ℚ) (hv : ∀ i ∈ s, 0 ≤ v i) :
    clipped s v r 1 ≤ ∑ i ∈ s, v i := by
  exact Finset.sum_le_sum fun i hi =>
    mul_le_of_le_one_right (hv i hi) (min_le_right _ _)

/-- At current quantities, an excess over base origin unit values
forces at least one increasing average among continuing origins. -/
theorem increase (q p u : I → ℚ)
    (hq : ∀ i ∈ s, 0 ≤ q i)
    (rise : (∑ i ∈ s, p i * q i) < ∑ i ∈ s, u i * q i) :
    ∃ i ∈ s, 0 < q i ∧ p i < u i := by
  by_contra h
  apply (not_lt.mpr _ rise)
  apply Finset.sum_le_sum
  intro i hi
  rcases (hq i hi).eq_or_lt with same | pos
  · rw [← same]
    simp
  · exact mul_le_mul_of_nonneg_right
      (le_of_not_gt (fun hp => h ⟨i,hi,pos,hp⟩)) pos.le

/-- d is the change in origin volume and p its old average value per unit.
If a falling total costs more even at base values, at least one gaining
origin had a strictly larger unit value than some declining origin. -/
theorem switch (d p : I → ℚ)
    (hp : ∀ i ∈ s, 0 ≤ p i)
    (fall : (∑ i ∈ s, d i) ≤ 0)
    (rise : 0 < ∑ i ∈ s, p i * d i) :
    ∃ i ∈ s, ∃ j ∈ s, 0 < d i ∧ d j < 0 ∧ p j < p i := by
  classical
  have nonempty : (s.filter (fun i => 0 < d i)).Nonempty := by
    by_contra h
    apply (not_lt.mpr _ rise)
    apply Finset.sum_nonpos
    intro i hi
    have nd : d i ≤ 0 := le_of_not_gt fun hd => h ⟨i, Finset.mem_filter.mpr ⟨hi, hd⟩⟩
    exact mul_nonpos_of_nonneg_of_nonpos (hp i hi) nd
  obtain ⟨i, hi, top⟩ := Finset.exists_max_image _ p nonempty
  obtain ⟨mem, gain⟩ := Finset.mem_filter.mp hi
  by_contra h
  have bound : (∑ j ∈ s, p j * d j) ≤ ∑ j ∈ s, p i * d j := by
    apply Finset.sum_le_sum
    intro j hj
    rcases lt_trichotomy (d j) 0 with neg | eq | pos
    · have price : p i ≤ p j :=
        le_of_not_gt (fun hlt => h ⟨i,mem,j,hj,gain,neg,hlt⟩)
      exact mul_le_mul_of_nonpos_right price neg.le
    · simp [eq]
    · exact mul_le_mul_of_nonneg_right (top j (Finset.mem_filter.mpr ⟨hj,pos⟩)) pos.le
  rw [← Finset.mul_sum] at bound
  exact (not_lt_of_ge (bound.trans (mul_nonpos_of_nonneg_of_nonpos (hp i mem) fall))) rise

end ResearchLab.UnitValues
