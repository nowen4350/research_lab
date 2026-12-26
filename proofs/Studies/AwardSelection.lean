import ResearchLab.Economics.Exposure

/-! Failure of the paid increment in the cooling auction. The three columns
are regret relative to the same whole-block benchmarks, summed over the
signed contracts. The buyer learns usable capacity before stocking up. -/

namespace Studies.AwardSelection

open ResearchLab.Exposure

def worst (signed failed : ℕ) : ℕ :=
  let good := signed - failed
  max (5230 * good + 11506 * failed)
    (max (3138 * good + 5230 * failed) (5230 * good + 5230 * failed))

/-- The same delay realizes the maximum for both delivery states. -/
theorem total (signed failed : ℕ) (h : failed ≤ signed) :
    worst signed failed = 5230 * signed + 6276 * failed := by
  dsimp only [worst]
  omega

/-- Strictly better than 50,000 reliable slots, including all paid failures. -/
theorem cheaper (signed failed : ℕ) (h : failed ≤ signed) :
    worst signed failed < 6276 * signed ↔ 6 * failed < signed := by
  rw [total _ _ h]
  omega

/-- Given only marginal counts, the improvement must survive every
possible overlap between suppliers who sign and those who would fail. -/
theorem guaranteed (n bad signed : ℕ) (hb : bad ≤ n) (hs : signed ≤ n) :
    (∀ x, Table n bad signed x → worst signed x < 6276 * signed) ↔
      6 * min signed bad < signed := by
  constructor
  · intro all
    have atMax : Table n bad signed (min signed bad) := by
      rw [joint _ _ _ _ hb, interval]
      omega
    exact (cheaper _ _ (min_le_left _ _)).mp (all _ atMax)
  · intro bound x hx
    rw [joint _ _ _ _ hb, interval] at hx
    exact (cheaper _ _ (by omega)).mpr (by omega)

/-- Identical eligible, failing and signing counts permit opposite choices. -/
theorem reversal :
    (Table 100 10 50 5 ∧ worst 50 5 < 6276 * 50) ∧
    (Table 100 10 50 10 ∧ 6276 * 50 < worst 50 10) := by
  exact ⟨⟨⟨5, 45, 45, by decide⟩, by decide⟩, ⟨⟨0, 40, 50, by decide⟩, by decide⟩⟩

end Studies.AwardSelection
