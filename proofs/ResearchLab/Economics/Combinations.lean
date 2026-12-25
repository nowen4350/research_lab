import Std.Tactic

/-! A single-source item and a two-input item sharing stock.
The second item always needs one alternate and may use either source
for its other part. Count only qualified, compatible items in one horizon. -/

namespace ResearchLab.Combinations

def CanBuild (one two primary alternate : Nat) : Prop :=
  ∃ mixed ≤ two, one + mixed ≤ primary ∧ two + (two-mixed) ≤ alternate

theorem possible (one two primary alternate : Nat) :
    CanBuild one two primary alternate ↔
    one ≤ primary ∧ two ≤ alternate ∧ one + 2*two ≤ primary + alternate := by
  constructor
  · rintro ⟨m,h,i,j⟩
    omega
  · intro h
    exact ⟨2*two-alternate, by omega, by omega, by omega⟩

theorem necessary (one two primary alternate : Nat)
    (ok : CanBuild one two primary alternate) :
    ∀ mixed, (mixed ≤ two ∧ one + mixed ≤ primary ∧ two + (two-mixed) ≤ alternate) ↔
      2*two - alternate ≤ mixed ∧ mixed ≤ min two (primary - one) := by
  have h := (possible _ _ _ _).mp ok
  intro m
  omega

theorem double (one two primary alternate : Nat) :
    CanBuild (2*one) (2*two) primary alternate ↔
    2*one ≤ primary ∧ 2*two ≤ alternate ∧ 2*(one+2*two) ≤ primary + alternate := by
  rw [possible]
  omega

end ResearchLab.Combinations
