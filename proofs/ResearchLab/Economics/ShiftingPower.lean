import Std

/-! One verifiable report, two possible outside options. Integer payoffs and
unnormalized joint weights can be rescaled separately. Either strict veto
reopens the bargain. A nonnegative interruption cost is common across states. -/

namespace ResearchLab.ShiftingPower

/-- US compares its residual with reopening first. China can then veto. -/
def reopened (s d u c x v w : Int) : Int :=
  if s - x < s - d - v - u ∨ x < v - c then w else 0

def mass (s d u c l h a b x : Int) : Int :=
  reopened s d u c x l a + reopened s d u c x h b

def minimum (d u c l h a b : Int) : Int :=
  if h - l ≤ d + u + c then 0 else min a b

/-- Cover both states if possible, otherwise cover the heavier one. -/
def quote (d u c l h a b : Int) : Int :=
  if h - l ≤ d + u + c ∨ a < b then max 0 (h - c) else l

/-- Exact minimum weight reopened by any single quote, with a legal witness. -/
theorem optimal {s d u c l h a b : Int} (hd : 0 ≤ d) (hu : 0 ≤ u) (hc : 0 ≤ c)
    (hl : 0 ≤ l) (hord : l ≤ h) (hs : h ≤ s - d) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    let q := quote d u c l h a b
    let m := minimum d u c l h a b
    0 ≤ q ∧ q ≤ s ∧ mass s d u c l h a b q = m ∧
      ∀ x, m ≤ mass s d u c l h a b x := by
  dsimp only
  refine ⟨?_, ?_, ?_, ?_⟩
  · unfold quote
    split <;> omega
  · unfold quote
    split <;> omega
  · unfold quote
    split <;> unfold mass reopened minimum <;> repeat' first | split | omega
  · intro x
    unfold minimum mass reopened
    repeat' first | split | omega

/-- In one report pool, an initial joint margin g (already weighted)
can pay for all equilibrium interruptions exactly at this threshold. -/
theorem affordable {s d u c l h a b g : Int} (hd : 0 ≤ d) (hu : 0 ≤ u) (hc : 0 ≤ c)
    (hl : 0 ≤ l) (hord : l ≤ h) (hs : h ≤ s - d) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    (∃ x, 0 ≤ x ∧ x ≤ s ∧ d * mass s d u c l h a b x ≤ g) ↔
      d * minimum d u c l h a b ≤ g := by
  obtain ⟨hq, hqs, he, bound⟩ := optimal hd hu hc hl hord hs ha hb
  constructor
  · rintro ⟨x, _, _, hx⟩
    exact Int.le_trans (Int.mul_le_mul_of_nonneg_left (bound x) hd) hx
  · intro hg
    exact ⟨_, hq, hqs, by rw [he]; exact hg⟩

end ResearchLab.ShiftingPower
