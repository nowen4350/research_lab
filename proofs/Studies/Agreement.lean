import ResearchLab.Economics.Standing
import ResearchLab.Economics.WarningTest

/-! Distinguish an available set from a committed set. The only empirical
    claim below is a comparison of squared errors on recorded identities. -/

namespace Studies.Agreement

open ResearchLab.Participation ResearchLab.Standing

def rotating (t : Bool) : Finset Bool := {t}

def one (_ _ : Bool) : ℝ := 1

theorem rotation :
    (∀ t, Possible (quorum Bool 1) (one t) (one t) (rotating t)) ∧
      ¬ SameTeam (quorum Bool 1) rotating one one := by
  apply varying _ _ _ false (by intros; simp [one])
  · intro t
    simp [willing,one,rotating]
  · have zer : common rotating one one false = ∅ := by
      ext i
      rw [member]
      cases i <;> simp [rotating,one]
    rw [zer]
    simp

/-- A single willing participant suffices only if the same person can serve throughout. -/
theorem any {ι τ : Type*} [DecidableEq ι] (members : τ → Finset ι)
    (v c : τ → ι → ℝ) (first : τ) (hc : ∀ t i, 0 < c t i)
    (ok : ∀ t i, c t i ≤ v t i) :
    SameTeam (quorum ι 1) members v c ↔ ∃ i, ∀ t, i ∈ members t := by
  rw [throughout _ _ _ _ first hc]
  change 0 < (common members v c first).card ↔ _
  rw [Finset.card_pos]
  refine exists_congr fun i => ?_
  simp only [member,ok,and_true]

open ResearchLab.WarningTest

def history : List Counts :=
  [(200,141,0),(134,394,0),(256,82,0),(80,114,0)]

def later : List Counts :=
  [(46,31,0),(29,80,0),(94,29,0),(25,40,0)]

/-- Reduction is between 12.49 and 12.5 percent of the baseline loss.
    The intervals are intentionally strict. -/
def before (c : Cell) : ℚ :=
  c.negative*c.base^2 + c.positive*(1-c.base)^2

set_option maxRecDepth 8000
set_option maxHeartbeats 2500000

theorem interval :
    let rows := applyModel history later
    1249 * total before rows < 10000 * total known rows ∧
      8 * total known rows < total before rows := by
  decide +kernel

end Studies.Agreement
