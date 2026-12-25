import ResearchLab.Economics.FixedOrders
import ResearchLab.Economics.FirstVisit
import ResearchLab.Economics.Priority
import Mathlib.Tactic.NormNum

/-! The same physical shock supports two different production paths.
The final two results concern origin accounting, not rationing. -/

namespace Studies.OrderRules

open ResearchLab.FixedOrders

theorem fixed_case :
    Plan (1/5) (fun n => (9/10)^n)
      (fun n => sales (1/5) (9/10) * (9/10)^n) := by
  exact fixed _ _ (by norm_num) (by norm_num) (by norm_num)

theorem sustaining :
    Plan (1/5) (fun _ => 1) (fun _ => 1-1/5) ∧
    ∀ x y, Plan (1/5) x (fun _ => y) → y ≤ 4/5 := by
  constructor
  · exact sustained _ (by norm_num)
  · intro x y h
    have := ceiling _ (by norm_num : (1:ℝ)/5 ≤ 1) x y h
    linarith

theorem same_loss :
    sales (1/5) (9/10) = 82/100 ∧
    (9/10:ℝ)^11 < 32/100 ∧ 97/100 * sales (1/5) (9/10) < 4/5 := by
  norm_num [sales]

theorem eventually (ε : ℝ) (h : 0 < ε) :
    ∃ n : ℕ, (9/10:ℝ)^n < ε :=
  cliff _ _ (by norm_num) h

/-- First protect the old order for 18 per hundred, without raising it to 20.
The first batch is prebuilt. Output thereafter is 90, final delivery 72. -/
theorem protect_orders :
    Plan (1/5) (fun n => if n = 0 then 1 else 9/10)
      (fun n => if n = 0 then 82/100 else 72/100) ∧
    (72:ℝ)/100 < 1-1/5 := by
  refine ⟨⟨rfl, fun n => ?_⟩, by norm_num⟩
  cases n <;> norm_num

open ResearchLab.Priority

/-- Two units on each book and two ready to sell. The producer has no
complement. Protecting its orders first diverts one unit to no end. -/
theorem blocked_orders (v : ℚ) : room 2 2 (1/2) = 1 ∧ gain 1 0 v 1 = -1 :=
  ⟨by norm_num [room, min_def], blocked _ _ _ _ (by decide) (by decide)⟩

/-- With enough complement for half a unit more, halfway beats both endpoints.
The unit value of future delivery is an assumption for this example. -/
theorem middle (d : ℚ) (h : 0 ≤ d) (le : d ≤ 1) :
    gain 1 (3/2) 2 d ≤ gain 1 (3/2) 2 (1/2) ∧
    gain 1 (3/2) 2 (1/2) > max (gain 1 (3/2) 2 0) (gain 1 (3/2) 2 1) := by
  have opt := (optimum 1 (3/2) 2 1 d h le (by decide)).2.2
  rw [show useful 1 (3/2) 1 = 1/2 by norm_num [useful, min_def, max_def]] at opt
  exact ⟨opt, by norm_num [gain, min_def, max_def]⟩

open ResearchLab.FirstVisit Finset

variable {I : Type*} (s : Finset I) (hit : I → Bool) (w : I → I → ℝ)
  (pos : ∀ i ∈ s, ∀ j, 0 ≤ w i j) (budget : ∀ j, (∑ i ∈ s, w i j) ≤ 1)
  (f : I → ℝ) (ok : ∀ j ∈ s, 0 ≤ f j)

include pos budget ok in
/-- For any nonnegative final orders, a uniform stopping tolerance
bounds how much more origin exposure can be found by following the links. -/
theorem remaining_cost (n k : ℕ) (tol : ℝ)
    (small : ∀ j ∈ s, remaining s hit w n j ≤ tol) :
    (∑ j ∈ s, f j * lower s hit w (n+k) j) ≤
    (∑ j ∈ s, f j * lower s hit w n j) + (∑ j ∈ s, f j)*tol := by
  rw [Finset.sum_mul, ← Finset.sum_add_distrib]
  apply sum_le_sum
  intro j hj
  rw [← mul_add]
  exact mul_le_mul_of_nonneg_left ((extension s hit w pos budget n k j).2.trans
    (add_le_add_right (small j hj) _)) (ok j hj)

include pos ok in
/-- Deleting direct handoffs from the purchaser to the stopped origin
isolates a subset of paths if no deleted weight is reassigned. -/
theorem handoff (v : I → I → ℝ) (nonneg : ∀ i ∈ s, ∀ j, 0 ≤ v i j)
    (less : ∀ i ∈ s, ∀ j, v i j ≤ w i j) (n : ℕ) :
    (∑ j ∈ s, f j * lower s hit v n j) ≤
    ∑ j ∈ s, f j * lower s hit w n j := by
  exact sum_le_sum fun j hj =>
    mul_le_mul_of_nonneg_left (deletion s hit w pos v nonneg less n j) (ok j hj)

end Studies.OrderRules
