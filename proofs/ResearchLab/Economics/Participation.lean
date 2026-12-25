import Mathlib.Data.Real.Basic
import Mathlib.Data.Finset.Powerset
import Mathlib.Data.Finset.Max
import Mathlib.Tactic.Linarith

/-! A finite public good with arbitrary groups of complementary and
    interchangeable participants. The payoff units are individual. -/

namespace ResearchLab.Participation

noncomputable section
open Finset

variable {ι : Type*} [DecidableEq ι]

/-- The rule may require several different roles. Adding a participant
    cannot, by itself, undo the public service. -/
structure Rule (ι : Type*) where
  good : Finset ι → Prop
  larger : ∀ {s t}, s ⊆ t → good s → good t

variable (g : Rule ι) (v c : ι → ℝ) (s : Finset ι)

/-- Net cost relative to the outside option. All parties get the service
    value if provided, including those who did not contribute. -/
def payoff (i : ι) : ℝ := by
  classical
  exact (if g.good s then v i else 0) - (if i ∈ s then c i else 0)

def Stable : Prop :=
  (∀ i ∈ s, payoff g v c (s.erase i) i ≤ payoff g v c s i) ∧
  (∀ i ∉ s, payoff g v c (insert i s) i ≤ payoff g v c s i)

def Essential : Prop := ∀ i ∈ s, ¬ g.good (s.erase i)

def willing (roster : Finset ι) : Finset ι := roster.filter fun i => c i ≤ v i

theorem characterize (hc : ∀ i, 0 < c i) (ok : g.good s) :
    Stable g v c s ↔ Essential g s ∧ ∀ i ∈ s, c i ≤ v i := by
  classical
  constructor
  · rintro ⟨hs,_⟩
    have pick : ∀ i ∈ s, ¬ g.good (s.erase i) ∧ c i ≤ v i := by
      intro i hi
      have h := hs i hi
      by_cases left : g.good (s.erase i)
      · simp only [payoff, ok, hi, left, if_true, notMem_erase, if_false] at h
        linarith [hc i]
      · refine ⟨left,?_⟩
        simp only [payoff, ok, hi, left, if_true, notMem_erase, if_false] at h
        linarith
    exact ⟨fun i hi => (pick i hi).1,fun i hi => (pick i hi).2⟩
  · rintro ⟨key,hv⟩
    constructor
    · intro i hi
      simp only [payoff, ok, hi, key i hi, if_true, notMem_erase, if_false]
      linarith [hv i hi]
    · intro i hi
      have eg := g.larger (subset_insert i s) ok
      simp only [payoff, ok, eg, hi, if_true, mem_insert_self, if_false]
      linarith [hc i]

theorem idle (hc : ∀ i, 0 ≤ c i) (solo : ∀ i, ¬ g.good {i}) :
    Stable g v c ∅ := by
  classical
  refine ⟨by simp,?_⟩
  intro i _
  have bad : ¬ g.good ∅ := fun ok => solo i (g.larger (empty_subset _) ok)
  simp [payoff, bad, solo i, hc i]

/-- A finite roster bounds possible supporters. Outside actors have the
    same deployment choices in the stability test, so the result even
    rules out profitable participation by anyone left off the roster. -/
def Possible (roster : Finset ι) : Prop :=
  ∃ t ⊆ roster, g.good t ∧ Stable g v c t

theorem smaller {u : Finset ι} (h : g.good u) :
    ∃ t ⊆ u, g.good t ∧ Essential g t := by
  classical
  let choices := u.powerset.filter g.good
  have ok : choices.Nonempty := ⟨u,by simp [choices,h]⟩
  obtain ⟨t,ht,least⟩ := exists_min_image choices Finset.card ok
  obtain ⟨sub,pass⟩ := mem_filter.mp ht
  refine ⟨t,mem_powerset.mp sub,pass,?_⟩
  intro i hi after
  have he : t.erase i ⊆ u := (erase_subset i t).trans (mem_powerset.mp sub)
  have lower := least (t.erase i) (mem_filter.mpr ⟨mem_powerset.mpr he,after⟩)
  have one := card_erase_add_one hi
  omega

/-- Exact existence, including non-additive and asymmetric provision rules.
    It says nothing about selection among equilibria. -/
theorem existence (hc : ∀ i, 0 < c i) :
    Possible g v c s ↔ g.good (willing v c s) := by
  constructor
  · rintro ⟨t,sub,ok,eq⟩
    have hv := ((characterize g v c t hc ok).mp eq).2
    exact g.larger (fun i hi => mem_filter.mpr ⟨sub hi,hv i hi⟩) ok
  · intro h
    obtain ⟨t,sub,ok,key⟩ := smaller g h
    exact ⟨t,fun _ hi => (mem_filter.mp (sub hi)).1,ok,
      (characterize g v c t hc ok).mpr ⟨key,fun _ hi => (mem_filter.mp (sub hi)).2⟩⟩

theorem easier {v' c' : ι → ℝ} (hc : ∀ i, 0 < c i) (hc' : ∀ i, 0 < c' i)
    (better : ∀ i ∈ s, c i ≤ v i → c' i ≤ v' i)
    (ok : Possible g v c s) : Possible g v' c' s := by
  rw [existence g v' c' s hc']
  apply g.larger _ ((existence g v c s hc).mp ok)
  intro i hi
  obtain ⟨mem,h⟩ := mem_filter.mp hi
  exact mem_filter.mpr ⟨mem, better i mem h⟩

/-- With a common lower corner in the value-cost box one fixed
    participant set suffices even before the payoffs are observed. -/
theorem robust (hc : ∀ i, 0 < c i) :
    (∃ t ⊆ s, g.good t ∧ ∀ v' c' : ι → ℝ, (∀ i, v i ≤ v' i) →
      (∀ i, 0 < c' i ∧ c' i ≤ c i) → Stable g v' c' t) ↔
    g.good (willing v c s) := by
  rw [← existence g v c s hc]
  constructor
  · rintro ⟨t,sub,ok,safe⟩
    exact ⟨t,sub,ok,safe v c (fun _ => le_rfl) (fun i => ⟨hc i,le_rfl⟩)⟩
  · rintro ⟨t,sub,ok,eq⟩
    obtain ⟨key,h⟩ := (characterize g v c t hc ok).mp eq
    refine ⟨t,sub,ok,?_⟩
    intro v' c' hv' hc'
    exact (characterize g v' c' t (fun i => (hc' i).1) ok).mpr
      ⟨key,fun i hi => (hc' i).2.trans ((h i hi).trans (hv' i))⟩

def quorum (ι : Type*) (m : ℕ) : Rule ι where
  good t := m ≤ t.card
  larger sub h := h.trans (card_le_card sub)

theorem threshold (m : ℕ) (hc : ∀ i, 0 < c i) :
    Possible (quorum ι m) v c s ↔ m ≤ (willing v c s).card :=
  existence _ v c s hc

/-- Cheaper technology can reduce compliance costs and improve the
    outside option at the same time. The net effect is what matters. -/
theorem shift (cost value saved outside : ℝ) :
    cost - saved + outside ≤ value ↔ outside - saved ≤ value - cost := by
  constructor <;> intro h <;> linarith

end
end ResearchLab.Participation
