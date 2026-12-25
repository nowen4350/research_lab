import ResearchLab.Economics.Distribution

namespace Studies.Weights

open ResearchLab.Distribution
open Policy

/-- Revenue in whole dollars over a consecutive twelve-month period.
    Yearly totals are compared to limits stated in millions of dollars.
    The other conditions must still hold. -/
def screen (covered : Bool) (limit total : ℕ) : Prop :=
  covered = true ∧ limit*1000000 < total

theorem changed_review (business : Bool) (revenue : ℕ) :
    (screen business 1000 revenue ∧ ¬screen business 10000 revenue) ↔
    business = true ∧ 1000000000 < revenue ∧ revenue ≤ 10000000000 := by
  unfold screen
  cases business <;> simp

/-- Net release worth three alone but minus two against a rival,
    before any extra value from wider permission. -/
def challenger : Firm := ⟨3,-5,2,4⟩

theorem optional_provider :
    Pair challenger challenger conditional hosted ∧
    Pair challenger challenger hosted conditional ∧
    (∀ a b, Pair challenger challenger a b → publicWeights a ≠ publicWeights b) := by
  exact ⟨⟨by decide,by decide⟩,⟨by decide,by decide⟩,
    (substitutes challenger challenger (by decide) (by decide) (by decide) (by decide)).2.2⟩

/-- A different market. Either both publish or neither publishes.
    In isolation each producer would prefer to wait. -/
def complement : Firm := ⟨-4,6,1,2⟩

theorem coordination :
    Pair complement complement hosted hosted ∧
    Pair complement complement conditional conditional :=
  ⟨⟨by decide,by decide⟩,⟨by decide,by decide⟩⟩

end Studies.Weights
