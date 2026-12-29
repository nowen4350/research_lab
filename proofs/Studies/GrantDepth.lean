import ResearchLab.Information.QueryDepth

/-!
Applicant and product grant totals are fixed. A binary answer x contributes
(Dg − m)x to the score numerator where D counts feasible assignments and m
counts assignments granting the row. Unknown answers vary independently in
the sense of feasibility, with no probabilities attached.
-/
namespace Studies.GrantDepth

open ResearchLab.QueryDepth Finset

/-- Starting at the worse endpoint, learning a bit adds either zero or
the absolute coefficient. Negative coefficients reverse the answer. -/
theorem reorient (c x : ℤ) (bit : x = 0 ∨ x = 1) :
    c * x = min 0 c + (if 0 ≤ c then x else 1 - x) * |c| := by
  rcases bit with h|h <;> subst x <;> by_cases hc : 0 ≤ c
  all_goals first
    | simp [hc, abs_of_nonneg hc]
    | simp [hc, abs_of_neg (not_le.mp hc), min_eq_right (not_le.mp hc).le]

/-- Numerators are in units of 1/D excess grants. -/
structure Register where
  unread : ℕ
  low : ℤ
  smallest : ℤ
  subtotal : ℤ
  deriving DecidableEq

def first : Register := ⟨84, -532079664, 1665872, 530574254⟩
def second : Register := ⟨17, -137, 9, 133⟩

variable {ι : Type} [DecidableEq ι]

/-- The private replay must exhibit the subset without reusing the
lightest row. Equalities of rounded probabilities would not suffice. -/
def Measured (r : Register) (w : ι → ℤ) (s : Finset ι) : Prop :=
  s.card = r.unread ∧ ∃ i ∈ s, w i = r.smallest ∧ (∀ j ∈ s, w i ≤ w j) ∧
    ∃ t ⊆ s.erase i, ∑ j ∈ t, w j = r.subtotal

/-- Exactly the measured number of queries is the smallest worst-case
budget deciding whether the conditional score is strictly positive. -/
theorem exact_depth (r : Register) (list : r = first ∨ r = second)
    (w : ι → ℤ) (s : Finset ι) (data : Measured r w s) :
    Can w s r.low r.unread ∧ ∀ k, Can w s r.low k → r.unread ≤ k := by
  obtain ⟨size, i, hi, step, least, t, sub, total⟩ := data
  constructor
  · rw [← size]
    exact ResearchLab.QueryDepth.all w s r.low
  · intro k tree
    rw [← size]
    apply worst_case tree
    refine ⟨i, hi, least, t, sub, ?_⟩
    rw [total, step]
    rcases list with h|h <;> subst r <;> decide

end Studies.GrantDepth
