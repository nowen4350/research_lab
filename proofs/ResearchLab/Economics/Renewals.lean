import ResearchLab.Economics.Incidence
import Mathlib.Data.Finset.Max
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset

/-! A single price for a finite renewal cohort. Buyers accept ties. Each
buys its specified quantity or leaves. No distribution of switching costs,
smooth demand, pass-through rate or price-taking behavior is assumed. -/

namespace ResearchLab.Renewals
open Finset

variable {ι : Type*} (s : Finset ι) (weight ceiling : ι → ℝ)

noncomputable def units (p : ℝ) : ℝ :=
  ∑ i ∈ s, if p ≤ ceiling i then weight i else 0

noncomputable def gross (c p : ℝ) : ℝ := (p-c) * units s weight ceiling p

def Best (c p : ℝ) : Prop :=
  ∀ q, gross s weight ceiling c q ≤ gross s weight ceiling c p

/-- The one-account model adds up at a common quote. -/
theorem together (c p : ℝ) :
    gross s weight ceiling c p =
    ∑ i ∈ s, weight i * Incidence.payoff (ceiling i) c p := by
  unfold gross units Incidence.payoff
  rw [Finset.mul_sum]
  apply sum_congr rfl
  intro i _
  split <;> ring

theorem nonneg (w : ∀ i ∈ s, 0 ≤ weight i) (p : ℝ) :
    0 ≤ units s weight ceiling p := by
  apply Finset.sum_nonneg
  intro i hi
  split
  · exact w i hi
  · exact le_rfl

/-- Any quote is weakly dominated by a buyer ceiling or the break-even
quote. The latter gives zero even when the cohort is empty. -/
theorem endpoint (w : ∀ i ∈ s, 0 ≤ weight i) (c p : ℝ) :
    ∃ q ∈ insert c (s.image ceiling), gross s weight ceiling c p ≤ gross s weight ceiling c q := by
  classical
  by_cases profit : 0 < gross s weight ceiling c p
  · let active := s.filter (fun i => p ≤ ceiling i)
    have someone : active.Nonempty := by
      by_contra no
      have all (i : ι) (hi : i ∈ s) : ¬ p ≤ ceiling i :=
        fun h => no ⟨i, mem_filter.mpr ⟨hi,h⟩⟩
      have none : units s weight ceiling p = 0 :=
        sum_eq_zero (fun i hi => if_neg (all i hi))
      simp [gross, none] at profit
    obtain ⟨j, hj, smallest⟩ := exists_min_image active ceiling someone
    obtain ⟨inside, higher⟩ := mem_filter.mp hj
    have same : units s weight ceiling p = units s weight ceiling (ceiling j) := by
      apply sum_congr rfl
      intro i hi
      have iff : p ≤ ceiling i ↔ ceiling j ≤ ceiling i :=
        ⟨fun t => smallest i (mem_filter.mpr ⟨hi,t⟩), higher.trans⟩
      simp only [iff]
    refine ⟨ceiling j, mem_insert_of_mem (mem_image_of_mem _ inside), ?_⟩
    unfold gross
    rw [same]
    exact mul_le_mul_of_nonneg_right (by linarith)
      (nonneg s weight ceiling w _)
  · exact ⟨c,mem_insert_self .., by simpa [gross] using le_of_not_gt profit⟩

/-- Finite global optimizer. -/
theorem optimum (w : ∀ i ∈ s, 0 ≤ weight i) (c : ℝ) :
    ∃ p ∈ insert c (s.image ceiling), Best s weight ceiling c p := by
  classical
  obtain ⟨p,hp,top⟩ := exists_max_image (insert c (s.image ceiling))
    (gross s weight ceiling c) (insert_nonempty ..)
  refine ⟨p,hp,?_⟩
  intro q
  obtain ⟨v,hv,improves⟩ := endpoint s weight ceiling w c q
  exact improves.trans (top v hv)

/-- Net movement of every buyer's ceiling relative to unit cost is at
least d. Repricing at the shifted margin protects an explicit amount.
This holds for either sign of d. The old quote need not be optimal. -/
theorem protection (w : ∀ i ∈ s, 0 ≤ weight i)
    (revised : ι → ℝ) (c c' d p p' : ℝ)
    (floor : ∀ i ∈ s, ceiling i - c + d ≤ revised i - c')
    (optimal : Best s weight revised c' p') :
    gross s weight ceiling c p + d * units s weight ceiling p ≤
      gross s weight revised c' p' := by
  have eq : gross s weight ceiling c p + d * units s weight ceiling p =
      (p-c+d)*units s weight ceiling p := by unfold gross; ring
  rw [eq]
  by_cases margin : 0 ≤ p-c+d
  · let q := c'+(p-c+d)
    have same : units s weight ceiling p ≤ units s weight revised q := by
      apply Finset.sum_le_sum
      intro i hi
      by_cases yes : p ≤ ceiling i
      · have h : q ≤ revised i := by unfold q; linarith [floor i hi]
        simp [yes, h]
      · simp only [if_neg yes]
        split
        · exact w i hi
        · exact le_rfl
    apply le_trans _ (optimal q)
    unfold gross
    rw [show q-c' = p-c+d by unfold q; ring]
    exact mul_le_mul_of_nonneg_left same margin
  · have zero := optimal c'
    rw [gross, sub_self, zero_mul] at zero
    exact (mul_nonpos_of_nonpos_of_nonneg (le_of_not_ge margin)
      (nonneg s weight ceiling w p)).trans zero

/-- Bound both sides without assuming smooth demand. The lower bound uses
the original sales volume and the upper bound uses the revised volume. -/
theorem sandwich (w : ∀ i ∈ s, 0 ≤ weight i)
    (revised : ι → ℝ) (c c' lo hi p p' : ℝ)
    (bounds : ∀ i ∈ s, lo ≤ (revised i - c') - (ceiling i - c) ∧
      (revised i - c') - (ceiling i - c) ≤ hi)
    (first : Best s weight ceiling c p) (second : Best s weight revised c' p') :
    let change := gross s weight revised c' p' - gross s weight ceiling c p
    lo * units s weight ceiling p ≤ change ∧ change ≤ hi * units s weight revised p' := by
  have low := protection s weight ceiling w revised c c' lo p p'
    (fun i h => by linarith [(bounds i h).1]) second
  have high := protection s weight revised w ceiling c' c (-hi) p' p
    (fun i h => by linarith [(bounds i h).2]) first
  dsimp
  constructor <;> linarith

end ResearchLab.Renewals
