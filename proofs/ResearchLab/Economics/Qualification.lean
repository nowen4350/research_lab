import Mathlib.Combinatorics.Hall.Finite

/-! Count each physical unit once. A job needs one distinct unit admitted by
its qualification rule. Reassignment is allowed after an interruption is known. -/
namespace ResearchLab.Qualification
open Finset

variable {Job Unit : Type*} [Finite Job] [DecidableEq Unit]
    (choices : Job → Finset Unit)

/-- Deliver one compatible unit to each job, avoiding all unavailable units. -/
def Covers (lost : Finset Unit) : Prop :=
  ∃ f : Job → Unit, Function.Injective f ∧ ∀ j, f j ∈ choices j ∧ f j ∉ lost

theorem covers_iff (lost : Finset Unit) :
    Covers choices lost ↔
      ∀ s : Finset Job, s.card ≤ (s.biUnion choices \ lost).card := by
  have h (s : Finset Job) : s.biUnion (fun j => choices j \ lost) =
      s.biUnion choices \ lost := by
    ext u
    simp only [mem_biUnion, mem_sdiff]
    constructor
    · rintro ⟨j, hj, a, b⟩
      exact ⟨⟨j, hj, a⟩, b⟩
    · rintro ⟨⟨j, hj, a⟩, b⟩
      exact ⟨j, hj, a, b⟩
  simpa only [h, Covers, mem_sdiff] using
    (Finset.all_card_le_biUnion_card_iff_existsInjective' (fun j => choices j \ lost)).symm

/-- Lose one named group (which may be empty), then up to k more individual
units anywhere. Which jobs compete depends on the union of qualified stock. -/
def Survives (group : Finset Unit) (k : ℕ) : Prop :=
  ∀ other : Finset Unit, other.card ≤ k → Covers choices (group ∪ other)

theorem survives_iff (group : Finset Unit) (k : ℕ) :
    Survives choices group k ↔ ∀ s : Finset Job, s.Nonempty →
      s.card + k ≤ (s.biUnion choices \ group).card := by
  have diff (s : Finset Job) (other : Finset Unit) :
      s.biUnion choices \ (group ∪ other) = (s.biUnion choices \ group) \ other := by
    ext u
    simp [not_or, and_assoc]
  constructor
  · intro ok s hs
    let options := s.biUnion choices \ group
    have size : k ≤ options.card := by
      by_contra! few
      have h := (covers_iff choices _).mp (ok options few.le) s
      rw [diff] at h
      change s.card ≤ (options \ options).card at h
      simp at h
      exact hs.ne_empty h
    obtain ⟨lost, sub, eq⟩ := exists_subset_card_eq size
    have h := (covers_iff choices _).mp (ok lost eq.le) s
    rw [diff] at h
    change s.card ≤ (options \ lost).card at h
    have := card_sdiff_add_card_eq_card sub
    change s.card + k ≤ options.card
    omega
  · intro room other hk
    apply (covers_iff choices _).mpr
    intro s
    rw [diff]
    rcases s.eq_empty_or_nonempty with rfl|hs
    · simp
    have := room s hs
    have := le_card_sdiff other (s.biUnion choices \ group)
    omega

omit [Finite Job] in
/-- The same assignment witnesses success when all its edges survive. -/
theorem more_choices {wider : Job → Finset Unit} {group : Finset Unit} {k : ℕ}
    (extra : ∀ j, choices j ⊆ wider j)
    (ok : Survives choices group k) : Survives wider group k := by
  intro lost hk
  obtain ⟨f, unique, h⟩ := ok lost hk
  exact ⟨f, unique, fun j => ⟨extra j (h j).1, (h j).2⟩⟩

omit [Finite Job] in
/-- Exactly characterize what is identified if all edges between a verified
lower set and a possible upper set are admissible, including both extremes. -/
theorem identified {possible : Job → Finset Unit} (h : ∀ j, choices j ⊆ possible j)
    (group : Finset Unit) (k : ℕ) :
    (∀ actual : Job → Finset Unit, (∀ j, choices j ⊆ actual j) →
      (∀ j, actual j ⊆ possible j) → Survives actual group k) ↔
      Survives choices group k := by
  exact ⟨fun test => test choices (fun _ => Subset.rfl) h,
    fun ok _ extra _ => more_choices choices extra ok⟩

omit [Finite Job] in
theorem possible_iff {possible : Job → Finset Unit} (h : ∀ j, choices j ⊆ possible j)
    (group : Finset Unit) (k : ℕ) :
    (∃ actual : Job → Finset Unit, (∀ j, choices j ⊆ actual j) ∧
      (∀ j, actual j ⊆ possible j) ∧ Survives actual group k) ↔
      Survives possible group k := by
  constructor
  · rintro ⟨actual, _, extra, ok⟩
    exact more_choices actual extra ok
  · exact fun ok => ⟨possible, h, fun _ => Subset.rfl, ok⟩

end ResearchLab.Qualification
