import ResearchLab.Economics.MatchCover
import Mathlib.Data.Multiset.Basic
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! A product can be exchanged while leaving a whole vector of group counts
unchanged. The cost of marking products exempt from such swaps is bounded
below by any disjoint collection of violations. -/
namespace Studies.TariffSwaps

open ResearchLab.MatchCover

variable {I G : Type*}

/-- The other items' additive terms are constant in a one-for-one exchange.
The arbitrary bundle payoff can include interactions between all groups. -/
def score (group : I → G) (trade exposure : I → ℝ) (w : G → ℝ)
    (bundle : Multiset G → ℝ) (rest : Multiset G) (i : I) : ℝ :=
  bundle (group i ::ₘ rest) + trade i + w (group i) * exposure i

theorem swap (group : I → G) (trade exposure : I → ℝ) (w : G → ℝ)
    (bundle : Multiset G → ℝ) (rest : Multiset G) (i j : I)
    (hw : ∀ g, 0 ≤ w g) (hg : group i = group j)
    (ht : trade i < trade j) (he : exposure i ≤ exposure j) :
    score group trade exposure w bundle rest i < score group trade exposure w bundle rest j := by
  unfold score
  rw [hg]
  linarith [mul_le_mul_of_nonneg_left he (hw (group j))]

/-- Use disjoint listed and omitted product sets and unit capacities to count
distinct product exceptions. Each unmarked edge must be an attainable swap
for which the listed product weakly wins. -/
theorem exceptions (p : Network I I) (x : I → I → ℕ) (fit : Fits p x)
    (u v : I → Bool) (group : I → G) (trade exposure : I → ℝ) (w : G → ℝ)
    (bundle : Multiset G → ℝ) (others : I → Multiset G) (hw : ∀ g, 0 ≤ w g)
    (edges : ∀ i ∈ p.origins, ∀ j ∈ p.destinations, p.can i j →
      group i = group j ∧ trade i < trade j ∧ exposure i ≤ exposure j)
    (optimal : ∀ i ∈ p.origins, ∀ j ∈ p.destinations, p.can i j →
      u i ≠ true → v j ≠ true →
      score group trade exposure w bundle (others i) j ≤
      score group trade exposure w bundle (others i) i) :
    matched p x ≤ cost p u v := by
  apply ceiling p fit
  intro i hi j hj allowed
  by_cases a : u i = true
  · exact Or.inl a
  by_cases b : v j = true
  · exact Or.inr b
  obtain ⟨hg, ht, he⟩ := edges i hi j hj allowed
  exact False.elim ((swap group trade exposure w bundle (others i) i j hw hg ht he).not_ge
    (optimal i hi j hj allowed a b))

end Studies.TariffSwaps
