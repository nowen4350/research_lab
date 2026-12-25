import Mathlib.Algebra.Order.Archimedean.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! A single class can replenish itself. One unit uses a units as input.
Before the loss a share q of that input was bought domestically, the rest
imported. Zero starting inventories beyond one already made batch. -/
namespace ResearchLab.FixedOrders

noncomputable def sales (a q : ℝ) : ℝ := 1 - a*q

/-- Output x, final sales y. No imports and no stored intermediates.
Any excess can be discarded. End product can serve as next round's input. -/
def Plan (a : ℝ) (x y : ℕ → ℝ) : Prop :=
  x 0 = 1 ∧ ∀ n, 0 ≤ x n ∧ x n ≤ 1 ∧ 0 ≤ y n ∧ a * x (n+1) + y n ≤ x n

theorem fixed (a q : ℝ) (hu : a ≤ 1) (hq : 0 ≤ q) (hv : q ≤ 1) :
    Plan a (fun n => q^n) (fun n => sales a q * q^n) := by
  refine ⟨pow_zero _,fun n => ⟨pow_nonneg hq _,pow_le_one₀ hq hv,?_,?_⟩⟩
  · have l : a*q ≤ 1 := mul_le_one₀ hu hq hv
    exact mul_nonneg (sub_nonneg.mpr l) (pow_nonneg hq _)
  · unfold sales
    dsimp only
    rw [pow_succ]
    exact le_of_eq (by ring)

theorem sustained (a : ℝ) (ha : a ≤ 1) :
    Plan a (fun _ => 1) (fun _ => 1-a) := by
  refine ⟨rfl,fun n => ⟨zero_le_one, le_rfl, sub_nonneg.mpr ha, ?_⟩⟩
  simp

/-- Even a very small permanent loss of the imported part can yield
arbitrarily low fill under the unchanged outgoing proportions. -/
theorem cliff (q ε : ℝ) (hq : q < 1) (he : 0 < ε) : ∃ n : ℕ, q^n < ε :=
  exists_pow_lt_of_lt_one he hq

/-- The alternate rule gives up just the old imported amount each round. -/
theorem difference (a q : ℝ) : sales a q - (1-a) = a*(1-q) := by
  unfold sales
  ring

/-- An upper bound on constant final service even if the producer
chooses its allocation anew at every date. -/
theorem ceiling (a : ℝ) (hu : a ≤ 1)
    (x : ℕ → ℝ) (y : ℝ) (h : Plan a x (fun _ => y)) :
    y ≤ 1 - a := by
  by_contra not_le
  have bad := lt_of_not_ge not_le
  have c (n : ℕ) : x (n+1) + (y-(1-a)) ≤ x n := by
    have le := mul_le_mul_of_nonneg_left (h.2 (n+1)).2.1 (sub_nonneg.mpr hu)
    have step := (h.2 n).2.2.2
    dsimp at step
    linarith
  have d (n : ℕ) : x n + n * (y-(1-a)) ≤ 1 := by
    induction n with
    | zero => simp [h.1]
    | succ n ih =>
      push_cast
      linarith [c n]
  obtain ⟨n,hn⟩ := exists_nat_gt (1 / (y-(1-a)))
  have more := (div_lt_iff₀ (by linarith : 0 < y-(1-a))).mp hn
  linarith [(h.2 n).1, d n]

end ResearchLab.FixedOrders
