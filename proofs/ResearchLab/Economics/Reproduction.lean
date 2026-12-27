import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Activities use capacity this period and deliver stock at the next date.
Goods may include services, locations and ages. Accounting weights may vanish.
No claim about profit maximization, equilibrium, or consumer preferences. -/

namespace ResearchLab.Reproduction
open Finset

variable {I J : Type*}

noncomputable def value (s : Finset I) (p q : I → ℝ) : ℝ :=
  ∑ i ∈ s, p i * q i

noncomputable def flow (t : Finset J) (x : J → ℝ) (a : J → I → ℝ) (i : I) : ℝ :=
  ∑ j ∈ t, x j * a j i

variable (s : Finset I) (t : Finset J) (p : I → ℝ)
variable (a b : J → I → ℝ) (x : J → ℝ)

theorem total :
    value s p (flow t x a) = ∑ j ∈ t, x j * value s p (a j) := by
  simp only [value,flow,mul_sum]
  rw [sum_comm]
  apply sum_congr rfl
  intro j _
  exact sum_congr rfl (fun i _ => mul_left_comm _ _ _)

theorem menu {g : ℝ} (hx : ∀ j ∈ t, 0 ≤ x j)
    (certificate : ∀ j ∈ t, value s p (b j) ≤ g * value s p (a j)) :
    value s p (flow t x b) ≤ g * value s p (flow t x a) := by
  rw [total, total, mul_sum]
  apply sum_le_sum
  intro j hj
  rw [mul_left_comm g]
  exact mul_le_mul_of_nonneg_left (certificate j hj) (hx j hj)

/-- Stock on the right survives independently of utilization. Use keep = 0 for
perishable goods and add an idle/carry recipe to represent differing lifetimes. -/
theorem period {g keep : ℝ} {stock next consume extra : I → ℝ}
    (hg : 0 ≤ g) (hp : ∀ i ∈ s, 0 ≤ p i) (hx : ∀ j ∈ t, 0 ≤ x j)
    (certificate : ∀ j ∈ t, value s p (b j) ≤ g * value s p (a j))
    (capacity : ∀ i ∈ s, flow t x a i ≤ stock i)
    (account : ∀ i ∈ s, next i + consume i ≤
      keep * stock i + flow t x b i + extra i) :
    value s p next + value s p consume ≤
      (keep + g) * value s p stock + value s p extra := by
  have use : value s p (flow t x a) ≤ value s p stock :=
    sum_le_sum fun i hi => mul_le_mul_of_nonneg_left (capacity i hi) (hp i hi)
  have production := (menu s t p a b x hx certificate).trans
    (mul_le_mul_of_nonneg_left use hg)
  have output : value s p next + value s p consume ≤
      keep * value s p stock + value s p (flow t x b) + value s p extra := by
    unfold value
    rw [← sum_add_distrib, mul_sum, ← sum_add_distrib, ← sum_add_distrib]
    apply sum_le_sum
    intro i hi
    linarith only [mul_le_mul_of_nonneg_left (account i hi) (hp i hi)]
  linarith only [production,output]

/-- Convert a stream dated at t+1 into terminal units. -/
noncomputable def roll (g : ℝ) (y : ℕ → ℝ) : ℕ → ℝ
  | 0 => 0
  | t+1 => g * roll g y t + y t

/-- The activities and even the available technologies may change with history.
Only the common weighted bound must survive every choice. -/
theorem budget {g : ℝ} (hg : 0 ≤ g) (v c e : ℕ → ℝ)
    (step : ∀ t, v (t+1) + c t ≤ g * v t + e t) (n : ℕ) :
    v n + roll g c n ≤ g^n * v 0 + roll g e n := by
  induction n with
  | zero => simp [roll]
  | succ n ih =>
    rw [roll,roll,pow_succ]
    linarith only [step n,mul_le_mul_of_nonneg_left ih hg]

theorem sharp {g : ℝ} (v c e : ℕ → ℝ)
    (step : ∀ t, v (t+1) + c t = g * v t + e t) (n : ℕ) :
    v n + roll g c n = g^n * v 0 + roll g e n := by
  induction n with
  | zero => simp [roll]
  | succ n ih =>
    rw [roll,roll,pow_succ]
    linarith only [step n,congrArg (g * ·) ih]

theorem free {g : ℝ} (j : J) (zero : value s p (a j) = 0)
    (out : 0 < value s p (b j)) :
    ¬ value s p (b j) ≤ g * value s p (a j) := by
  rw [zero,mul_zero]
  exact not_le.mpr out

/-- A non-reproducing service supply limits additions even with perfect capital. -/
theorem linear {k : ℕ → ℝ} {paid supply : ℝ} (hp : 0 < paid)
    (billing : ∀ t, paid * (k (t+1) - k t) ≤ supply) (n : ℕ) :
    k n ≤ k 0 + n * (supply / paid) := by
  induction n with
  | zero => simp
  | succ n ih =>
    have h : k (n+1) - k n ≤ supply / paid := by
      rw [le_div_iff₀ hp, mul_comm]
      exact billing n
    push_cast
    linarith

theorem finite {k : ℕ → ℝ} {keep cap addition : ℝ} (h : 0 ≤ keep)
    (initial : k 0 ≤ cap) (limit : addition ≤ (1-keep)*cap)
    (step : ∀ t, k (t+1) ≤ keep * k t + addition) (n : ℕ) : k n ≤ cap := by
  induction n with
  | zero => exact initial
  | succ n ih => linarith only [limit,step n,mul_le_mul_of_nonneg_left ih h]

/-- LP rows may be signed. A nonnegative row price that covers every
objective coefficient bounds every primal feasible plan. -/
theorem dual {rhs : I → ℝ} {objective : J → ℝ}
    (hp : ∀ i ∈ s, 0 ≤ p i) (hx : ∀ j ∈ t, 0 ≤ x j)
    (rows : ∀ i ∈ s, flow t x a i ≤ rhs i)
    (cols : ∀ j ∈ t, objective j ≤ value s p (a j)) :
    value t objective x ≤ value s p rhs := by
  calc
    value t objective x ≤ value s p (flow t x a) := by
      rw [total]
      exact sum_le_sum fun j hj => by
        rw [mul_comm (objective j)]
        exact mul_le_mul_of_nonneg_left (cols j hj) (hx j hj)
    _ ≤ _ := sum_le_sum fun i hi => mul_le_mul_of_nonneg_left (rows i hi) (hp i hi)

/-- On a single balanced kit, each component uses the same pool of labor
and machine time. Fixed requirements sum before inversion. -/
theorem kit {g : ℝ} {labor : I → ℝ} (cost : 0 < ∑ i ∈ s, labor i) :
    (∑ i ∈ s, g * labor i) ≤ 1 ↔ g ≤ 1 / ∑ i ∈ s, labor i := by
  rw [← mul_sum,le_div_iff₀ cost]

end ResearchLab.Reproduction
