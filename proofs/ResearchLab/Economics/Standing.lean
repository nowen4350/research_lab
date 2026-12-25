import ResearchLab.Economics.Participation

/-! A fixed-role agreement across an arbitrary family of dates or
    contingencies. This is ex post stability with no intertemporal transfers.
    It does not assume independent costs, values or attendance. -/

namespace ResearchLab.Standing

open Finset ResearchLab.Participation

noncomputable section
variable {ι τ : Type*} [DecidableEq ι]

variable (g : Rule ι) (members : τ → Finset ι) (v c : τ → ι → ℝ)

/-- Everyone who can commit on all dates. One reference date supplies a
    finite bound even when the index type of actors or dates is infinite. -/
def common (first : τ) : Finset ι := by
  classical
  exact (members first).filter fun i => ∀ t, i ∈ members t ∧ c t i ≤ v t i

omit [DecidableEq ι] in
theorem member (first : τ) (i : ι) :
    i ∈ common members v c first ↔ ∀ t, i ∈ members t ∧ c t i ≤ v t i := by
  classical
  exact ⟨fun h => (mem_filter.mp h).2,fun h => mem_filter.mpr ⟨(h first).1,h⟩⟩

def SameTeam : Prop :=
  ∃ s, g.good s ∧ ∀ t, s ⊆ members t ∧ Stable g (v t) (c t) s

theorem throughout (first : τ) (cost : ∀ t i, 0 < c t i) :
    SameTeam g members v c ↔ g.good (common members v c first) := by
  constructor
  · rintro ⟨s,works,h⟩
    refine g.larger ?_ works
    intro i hi
    refine (member members v c first i).mpr fun t => ⟨(h t).1 hi,?_⟩
    exact ((characterize _ _ _ s (cost t) works).mp (h t).2).2 i hi
  · intro h
    obtain ⟨s,sub,works,key⟩ := smaller _ h
    refine ⟨s,works,fun t => ?_⟩
    have inc : ∀ i ∈ s, i ∈ members t ∧ c t i ≤ v t i := fun i hi =>
      (member members v c first i).mp (sub hi) t
    exact ⟨fun i hi => (inc i hi).1,
      (characterize _ _ _ s (cost t) works).mpr ⟨key, fun i hi => (inc i hi).2⟩⟩

/-- A rolling agreement can pick a different stable team at every date. -/
theorem renewable (cost : ∀ t i, 0 < c t i) :
    (∀ t, Possible g (v t) (c t) (members t)) ↔
      ∀ t, g.good (willing (v t) (c t) (members t)) :=
  forall_congr' fun t => existence _ _ _ _ (cost t)

theorem renewable_of_same (h : SameTeam g members v c) :
    ∀ t, Possible g (v t) (c t) (members t) := by
  obtain ⟨s,works,stable⟩ := h
  exact fun t => ⟨s,(stable t).1,works,(stable t).2⟩

/-- Even universally willing agents need overlapping membership. -/
theorem varying (first : τ) (cost : ∀ t i, 0 < c t i) (m : ℕ)
    (all : ∀ t, m ≤ (willing (v t) (c t) (members t)).card)
    (few : (common members v c first).card < m) :
    (∀ t, Possible (quorum ι m) (v t) (c t) (members t)) ∧
      ¬ SameTeam (quorum ι m) members v c :=
  ⟨fun t => (threshold _ _ _ m (cost t)).mpr (all t),
    fun s => Nat.not_le_of_lt few ((throughout _ _ _ _ first cost).mp s)⟩

end
end ResearchLab.Standing
