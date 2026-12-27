import ResearchLab.Economics.CopyDeadline

/-! Synthetic delivery calendars, one seed line, six rounds. -/
namespace Studies.FactoryLoop
open ResearchLab.CopyDeadline

def punctual (t : ℕ) : ℕ := 2 ^ t
def delayed (t : ℕ) : ℕ := if t = 1 then 1 else punctual t

theorem totals : punctual 6 = 64 ∧ delayed 6 = 64 := by decide

theorem paths : installed punctual 6 = 64 ∧ installed delayed 6 = 32 := by decide

/-- No other commissioning policy can make up the first lost round. -/
theorem missing {run : ℕ → ℕ} (kits : ∀ t, run t ≤ delayed t)
    (work : ∀ t, run (t + 1) ≤ run t * 2) : run 6 ≤ 32 :=
  (optimal kits work 6).trans (deadline delayed (j := 1) (by decide : 1 ≤ 6))

end Studies.FactoryLoop
