import ResearchLab.Economics.PriorOrders
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Tactic.NormNum

/-! Divisible units serving one domestic task and one export market.
These are hypotheses for a numerical example. -/
namespace Studies.LicenseDemand
open ResearchLab.PriorOrders Finset

theorem early :
    limit 120 0 90 0 = 0 ∧ limit 120 18 90 0 = 9 ∧
    limit 120 0 48 42 = 21 ∧ limit 120 18 48 42 = 30 ∧
    limit 120 0 0 90 = 30 ∧ limit 120 18 0 90 = 30 := by
  norm_num [limit, min_def]

theorem service :
    limit 120 0 0 108 = 12 ∧
    limit 120 0 0 (108/(27/20)) = 40 ∧
    limit 120 0 0 (108/2) = 27 ∧ (27/20:ℝ)*40 = 2*27 := by
  norm_num [limit, min_def]

theorem promise (x : ℝ) :
    (∀ u, 54 ≤ u → u ≤ 108 → x ≤ limit 120 0 0 u) ↔ x ≤ 12 := by
  rw [firm (by norm_num)]
  constructor
  · rintro ⟨a, b⟩
    linarith
  · intro h
    constructor <;> linarith

private theorem lower {u : ℝ} (a : 54 ≤ u) (b : u ≤ 108) :
    42 - (5/18)*u ≤ limit 120 0 0 u := by
  rw [feasible]
  constructor <;> linarith

theorem expected {I : Type*} (s : Finset I) (p u : I → ℝ)
    (hp : ∀ i ∈ s, 0 ≤ p i) (sum : ∑ i ∈ s, p i = 1)
    (support : ∀ i ∈ s, 54 ≤ u i ∧ u i ≤ 108) (avg : ∑ i ∈ s, p i*u i = 80) :
    178/9 ≤ (∑ i ∈ s, p i * limit 120 0 0 (u i)) ∧
      (∑ i ∈ s, p i * limit 120 0 0 (u i)) ≤ 40 := by
  constructor
  · have bound : ∀ i ∈ s, 42*p i - (5/18)*(p i*u i) ≤ p i*limit 120 0 0 (u i) := by
      intro i hi
      have h := support i hi
      linarith only [mul_le_mul_of_nonneg_left (lower h.1 h.2) (hp i hi)]
    have aux := sum_le_sum bound
    rw [sum_sub_distrib, ← mul_sum, ← mul_sum, avg, sum] at aux
    linarith
  · have bound : ∀ i ∈ s, p i*limit 120 0 0 (u i) ≤ 40*p i := by
      intro i hi
      have b : limit 120 0 0 (u i) ≤ 40 := by linarith only [(peak 120 0 0 (u i)).1]
      linarith only [mul_le_mul_of_nonneg_left b (hp i hi)]
    have aux := sum_le_sum bound
    rw [← mul_sum, sum] at aux
    linarith

theorem attained :
    (14/27:ℝ)*54 + (13/27)*108 = 80 ∧
    (14/27)*limit 120 0 0 54 + (13/27)*limit 120 0 0 108 = 178/9 ∧
    limit 120 0 0 80 = 40 := by
  norm_num [limit, min_def]

def comparison : List (String × List Nat) := [
    ("delivery", [120, 108, 12, 80, 40, 54, 27]),
    ("commitment", [120, 54, 80, 108, 12, 178, 9, 40]),
    ("order", [120, 0, 90, 0, 9, 42, 48, 21, 30, 90, 0, 30, 30])]
end Studies.LicenseDemand
