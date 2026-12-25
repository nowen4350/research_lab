import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Nat.Basic

/-! A finite shipment table. To certify an upper bound, mark some
origins and some destinations so every allowed edge touches a mark.
The price of the marks is their total supply and demand. -/

namespace ResearchLab.MatchCover

open Finset
variable {I J : Type*}

structure Network (I J : Type*) where
  origins : Finset I
  destinations : Finset J
  can : I → J → Prop
  supply : I → ℕ
  demand : J → ℕ

variable (p : Network I J)

def Fits (x : I → J → ℕ) : Prop :=
  (∀ i ∈ p.origins, (∑ j ∈ p.destinations, x i j) ≤ p.supply i) ∧
  (∀ j ∈ p.destinations, (∑ i ∈ p.origins, x i j) ≤ p.demand j) ∧
  (∀ i ∈ p.origins, ∀ j ∈ p.destinations, ¬ p.can i j → x i j = 0)

def Covers (u : I → Bool) (v : J → Bool) : Prop :=
  ∀ i ∈ p.origins, ∀ j ∈ p.destinations, p.can i j → u i = true ∨ v j = true

def matched (x : I → J → ℕ) : ℕ :=
  ∑ i ∈ p.origins, ∑ j ∈ p.destinations, x i j

def cost (u : I → Bool) (v : J → Bool) : ℕ :=
  (∑ i ∈ p.origins, if u i then p.supply i else 0) +
  ∑ j ∈ p.destinations, if v j then p.demand j else 0

theorem ceiling {x : I → J → ℕ} {u : I → Bool} {v : J → Bool}
    (h : Fits p x) (hc : Covers p u v) : matched p x ≤ cost p u v := by
  calc
    _ ≤ ∑ i ∈ p.origins, ∑ j ∈ p.destinations,
          ((if u i then x i j else 0) + (if v j then x i j else 0)) := by
        apply sum_le_sum
        intro i hi
        apply sum_le_sum
        intro j hj
        by_cases a : p.can i j
        · rcases hc i hi j hj a with e|e <;> simp [e]
        · simp [h.2.2 i hi j hj a]
    _ ≤ _ := by
        simp only [sum_add_distrib]
        apply Nat.add_le_add
        · apply sum_le_sum
          intro i hi
          cases u i <;> simp [h.1 i hi]
        · rw [sum_comm]
          apply sum_le_sum
          intro j hj
          cases v j <;> simp [h.2.1 j hj]

theorem optimal {x : I → J → ℕ} {u : I → Bool} {v : J → Bool}
    (h : Fits p x) (hc : Covers p u v) (equal : matched p x = cost p u v) :
    Fits p x ∧ ∀ y, Fits p y → matched p y ≤ matched p x := by
  refine ⟨h, ?_⟩
  intro y hy
  rw [equal]
  exact ceiling p hy hc

end ResearchLab.MatchCover
