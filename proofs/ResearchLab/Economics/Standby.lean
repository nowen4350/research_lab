import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset

/-! Standby services with diminishing returns. Within a scenario all units
    are accepted substitutes with disjoint capacity budgets. The same
    realized shock can reduce many suppliers' available quantities. -/

namespace ResearchLab.Standby

open Finset
variable {ι α : Type*}

structure Book (ι α : Type*) where
  cases : Finset α
  need : α → ℕ
  give : α → ι → ℕ

variable (b : Book ι α) (s t : Finset ι)

def covered (j : α) : ℕ := min (b.need j) (∑ i ∈ s, b.give j i)
def service : ℕ := ∑ j ∈ b.cases, covered b s j

theorem more (h : s ⊆ t) : service b s ≤ service b t := by
  apply sum_le_sum
  intro j _
  apply min_le_min_left
  exact sum_le_sum_of_subset_of_nonneg h (fun _ _ _ => Nat.zero_le _)

/-- An aggregate deficit allows every missing unit to sit in one
    period. Only a small absolute deficit protects individual periods. -/
theorem shortfall (j : α) (hj : j ∈ b.cases) (slack : ℕ)
    (h : ∑ x ∈ b.cases, b.need x ≤ service b s + slack) :
    b.need j ≤ covered b s j + slack := by
  have le : ∀ i, covered b s i ≤ b.need i := fun i => min_le_left ..
  have bound : (∑ x ∈ b.cases, (b.need x - covered b s x)) ≤ slack := by
    have eq : (∑ x ∈ b.cases, (b.need x - covered b s x)) + service b s =
        ∑ x ∈ b.cases, b.need x := by
      rw [service, ← Finset.sum_add_distrib]
      exact Finset.sum_congr rfl fun i _ => Nat.sub_add_cancel (le i)
    omega
  have one : b.need j - covered b s j ≤ slack :=
    le_trans (Finset.single_le_sum (f := fun i => b.need i - covered b s i)
      (fun _ _ => Nat.zero_le _) hj) bound
  omega

theorem exact_service :
    service b s = (∑ j ∈ b.cases, b.need j) ↔
      ∀ j ∈ b.cases, covered b s j = b.need j := by
  constructor
  · intro h j hj
    have lo := shortfall b s j hj 0 (by omega)
    exact le_antisymm (min_le_left ..) lo
  · exact fun h => Finset.sum_congr rfl h

variable [DecidableEq ι]

/-- The exact increment is the smaller of residual demand and new
    qualified availability, separately in every scenario. -/
theorem increase {i : ι} (hi : i ∉ s) (j : α) :
    covered b (insert i s) j = covered b s j +
      min (b.need j - covered b s j) (b.give j i) := by
  simp only [covered,sum_insert hi]
  omega

theorem diminishing (h : s ⊆ t) (i : ι) :
    service b (insert i t) + service b s ≤
    service b (insert i s) + service b t := by
  by_cases hit : i ∈ t
  · rw [insert_eq_of_mem hit,Nat.add_comm (service b t)]
    exact Nat.add_le_add_right (more b _ _ (subset_insert i s)) _
  have his : i ∉ s := fun a => hit (h a)
  unfold service
  rw [← sum_add_distrib,← sum_add_distrib]
  apply sum_le_sum
  intro j _
  rw [increase b t hit, increase b s his]
  have sub : (∑ a ∈ s, b.give j a) ≤ ∑ a ∈ t, b.give j a :=
    sum_le_sum_of_subset_of_nonneg h (fun _ _ _ => Nat.zero_le _)
  unfold covered
  omega

/-- An additive certificate for any proposed portfolio. The competing
    portfolio need not contain the alternatives already chosen. -/
theorem extra (m : ℕ)
    (bound : ∀ i ∈ t, service b (insert i s) ≤ service b s + m) :
    service b (s ∪ t) ≤ service b s + t.card*m := by
  induction t using Finset.induction_on with
  | empty => simp
  | @insert i t hi ih =>
    have old := ih (fun a ha => bound a (mem_insert_of_mem ha))
    have new := bound i (mem_insert_self ..)
    have loss := diminishing b s (s ∪ t) subset_union_left i
    rw [union_insert,card_insert_of_notMem hi,Nat.add_mul,one_mul]
    omega

theorem certificate (k m : ℕ) (size : t.card ≤ k)
    (bound : ∀ i ∈ t, service b (insert i s) ≤ service b s + m) :
    service b t ≤ service b s + k*m :=
  (more b _ _ subset_union_right).trans ((extra b s t m bound).trans
    (Nat.add_le_add_left (Nat.mul_le_mul_right _ size) _))

/-- Choosing a largest marginal gain among all candidates implies this
    weaker condition for every benchmark. -/
def Best (i : ι) : Prop :=
  ∀ j ∈ t, service b (insert j s) ≤ service b (insert i s)

def gap : ℕ := service b t - service b s

theorem contracts (i : ι) (k : ℕ) (size : t.card ≤ k)
    (pick : Best b s t i) :
    k * gap b (insert i s) t ≤ (k-1) * gap b s t := by
  have grow := more b s (insert i s) (subset_insert i s)
  by_cases done : service b t ≤ service b (insert i s)
  · simp only [gap, Nat.sub_eq_zero_of_le done, mul_zero, Nat.zero_le]
  let m := service b (insert i s)-service b s
  have enough : gap b s t ≤ k*m := by
    unfold gap
    apply Nat.sub_le_iff_le_add'.mpr
    exact certificate b s t k m size (fun j hj => (pick j hj).trans (by unfold m; omega))
  have cut : gap b s t = gap b (insert i s) t + m := by unfold gap m; omega
  have h := congrArg (fun n => k*n) cut
  change k * gap b s t = k * (gap b (insert i s) t + m) at h
  rw [Nat.mul_add] at h
  rw [Nat.sub_mul,one_mul]
  omega

/-- A history of unilateral additions. The set of eligible candidates
    must include the fixed comparison portfolio at every step. -/
inductive Run (b : Book ι α) (t start : Finset ι) : ℕ → Finset ι → Prop
  | begin : Run b t start 0 start
  | next {n s i} (first : Run b t start n s) (pick : Best b s t i) :
      Run b t start (n+1) (insert i s)

theorem geometric (start : Finset ι) (k n : ℕ) (size : t.card ≤ k)
    (path : Run b t start n s) :
    k^n * gap b s t ≤ (k-1)^n * gap b start t := by
  induction path with
  | begin => simp
  | @next n r i _ pick ih =>
    rw [pow_succ,pow_succ, mul_assoc, mul_assoc]
    calc
      _ ≤ k^n * ((k-1) * gap b r t) :=
        Nat.mul_le_mul_left _ (contracts b r t i k size pick)
      _ = (k-1) * (k^n * gap b r t) := by ac_rfl
      _ ≤ (k-1) * ((k-1)^n * gap b start t) := Nat.mul_le_mul_left _ ih
      _ = _ := by ac_rfl
end ResearchLab.Standby
