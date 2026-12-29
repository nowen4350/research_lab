import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Finset.Max
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! One plant needs a complete kit. A repair shop can take any one part.
The value of each individual part can differ. Prices are anonymous by part. -/
namespace ResearchLab.KitMarket

open Finset
variable {n : ℕ} {v : ℝ} {w p : Fin n → ℝ} {j : Fin n}

/-- Hard binary clauses. The kit conflicts with each repair choice, and
distinct repairs conflict. The soft clauses are the individual bits. -/
def Hard (a : Bool) (b : Finset (Fin n)) : Prop :=
  (∀ i, a = true → i ∉ b) ∧ (∀ i j, i ≠ j → i ∈ b → j ∉ b)

noncomputable def score (v : ℝ) (w : Fin n → ℝ) (a : Bool) (b : Finset (Fin n)) : ℝ :=
  (if a then v else 0) + ∑ i ∈ b, w i

theorem forms {a : Bool} {b : Finset (Fin n)} :
    Hard a b ↔ b = ∅ ∨ (a = false ∧ ∃ j, b = {j}) := by
  constructor
  · rintro ⟨ha, hb⟩
    rcases b.eq_empty_or_nonempty with h|⟨i,hi⟩
    · exact .inl h
    right
    refine ⟨by cases a <;> simp_all, i, ?_⟩
    ext k
    simp only [mem_singleton]
    exact ⟨fun hk => by_contra fun h => hb k i h hk hi, fun h => h.symm ▸ hi⟩
  · rintro (rfl|⟨rfl,i,rfl⟩) <;> simp [Hard]
    grind

/-- Return an optimal assignment and its universal upper bound. -/
theorem optimum (hv : 0 ≤ v) (hj : ∀ i, w i ≤ w j) :
    let a := decide (w j ≤ v)
    let b := if w j ≤ v then ∅ else ({j} : Finset (Fin n))
    Hard a b ∧ score v w a b = max v (w j) ∧
      ∀ c t, Hard c t → score v w c t ≤ score v w a b := by
  intro a b
  have hit : Hard a b ∧ score v w a b = max v (w j) := by
    by_cases h : w j ≤ v
    · simp [a,b,h,forms,score]
    · simp [a,b,h,forms,score,max_eq_right (le_of_not_ge h)]
  refine ⟨hit.1, hit.2, ?_⟩
  intro c t h
  rw [hit.2]
  rcases forms.mp h with rfl|⟨rfl,i,rfl⟩
  · cases c
    · simpa [score] using hv.trans (le_max_left v (w j))
    · simp [score]
  · simpa [score] using (hj i).trans (le_max_right v (w j))

inductive Sale (n : ℕ)
  | idle
  | kit
  | part (j : Fin n)

/-- At fixed prices each buyer maximizes value less payment, including
opting out. Unsold goods have price zero. Ties may clear. -/
def Clears (v : ℝ) (w p : Fin n → ℝ) (s : Sale n) : Prop :=
  (∀ i, 0 ≤ p i) ∧ match s with
    | .idle => v ≤ ∑ i, p i ∧ (∀ i, w i ≤ p i) ∧ ∀ i, p i = 0
    | .kit => (∑ i, p i) ≤ v ∧ ∀ i, w i ≤ p i
    | .part j => v ≤ ∑ i, p i ∧ p j ≤ w j ∧
        (∀ i, w i - p i ≤ w j - p j) ∧ ∀ i, i ≠ j → p i = 0

theorem kit_price (hw : ∀ i, 0 ≤ w i) :
    (∃ p, Clears v w p .kit) ↔ ∑ i, w i ≤ v := by
  refine ⟨?_,fun h => ⟨w,hw,h,fun _ => le_rfl⟩⟩
  rintro ⟨p,_,h,hp⟩
  exact (sum_le_sum fun i _ => hp i).trans h

theorem part_price (hv : 0 ≤ v) :
    (∃ p, Clears v w p (.part j)) ↔ v ≤ w j ∧ ∀ i, i ≠ j → w i + v ≤ w j := by
  constructor
  · rintro ⟨p,_,h,hj,hb,hu⟩
    rw [sum_eq_single j (fun i _ hi => hu i hi) (by simp)] at h
    refine ⟨h.trans hj, fun i hi => ?_⟩
    linarith [hb i, hu i hi]
  · rintro ⟨h,hb⟩
    let p (i : Fin n) : ℝ := if i = j then v else 0
    have hu : ∀ i, i ≠ j → p i = 0 := fun i hi => by simp [p,hi]
    refine ⟨p,fun i => by unfold p; split <;> simp [hv],?_,by simpa [p] using h,?_,hu⟩
    · rw [sum_eq_single j (fun i _ hi => hu i hi) (by simp)]
      simp [p]
    · intro i
      by_cases hi : i = j
      · subst i; exact le_rfl
      rw [hu i hi, show p j = v by simp [p]]
      linarith [hb i hi]

theorem equilibrium (hv : 0 < v) (hw : ∀ i, 0 ≤ w i) :
    (∃ s p, Clears v w p s) ↔
      (∑ i, w i) ≤ v ∨ ∃ j, v ≤ w j ∧ ∀ i, i ≠ j → w i + v ≤ w j := by
  constructor
  · rintro ⟨s,p,hp⟩
    cases s with
    | idle =>
      obtain ⟨_,h,_,hu⟩ := hp
      simp [hu] at h
      exact (hv.not_ge h).elim
    | kit => exact .inl ((kit_price hw).mp ⟨p,hp⟩)
    | part j => exact .inr ⟨j,(part_price hv.le).mp ⟨p,hp⟩⟩
  · rintro (h|⟨j,h⟩)
    · exact ⟨.kit,(kit_price hw).mpr h⟩
    · exact ⟨.part j,(part_price hv.le).mpr h⟩

end ResearchLab.KitMarket
