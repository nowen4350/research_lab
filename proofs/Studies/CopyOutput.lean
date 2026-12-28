import ResearchLab.Economics.CopyOutput

/-! Synthetic six-round examples. No observed factory rate is assumed. -/
namespace Studies.CopyOutput
open ResearchLab.CopyOutput

def stockpile (_ : ℕ) : ℕ := 63

theorem six : limit 1 0 stockpile 6 = 32 ∧ limit 1 1 stockpile 6 = 13 ∧
    limit 1 2 stockpile 6 = 9 ∧ limit 1 4 stockpile 6 = 6 := by
  simp [limit, area, early, stockpile]

theorem output_target (wait : ℕ) (goal : ℕ) :
    (∃ run, Feasible 1 wait stockpile run ∧ goal ≤ batches 1 wait run 6) ↔
      goal ≤ limit 1 wait stockpile 6 := by
  constructor
  · rintro ⟨run,h,hg⟩
    exact hg.trans (ceiling h 6)
  · intro h
    obtain ⟨run,ok,e⟩ := attain 1 wait (cap:=stockpile) (fun _ _ _ => le_rfl) 6
    exact ⟨run,ok,e.symm ▸ h⟩

end Studies.CopyOutput
