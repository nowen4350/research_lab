namespace ResearchLab

/-- An additional observation preserves possible outputs exactly when every
original state has a compatible replacement giving the same output. -/
theorem projection_unchanged_iff {S Y : Type}
    (prior observed : S → Prop) (output : S → Y) :
    (∀ y, (∃ s, prior s ∧ output s = y) ↔
          (∃ s, prior s ∧ observed s ∧ output s = y)) ↔
    (∀ s, prior s → ∃ t, prior t ∧ observed t ∧ output t = output s) := by
  constructor
  · intro h s hs
    exact (h (output s)).mp ⟨s, hs, rfl⟩
  · intro h y
    constructor
    · rintro ⟨s, hs, rfl⟩
      exact h s hs
    · rintro ⟨s, hs, _, hy⟩
      exact ⟨s, hs, hy⟩

end ResearchLab
