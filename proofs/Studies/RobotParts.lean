import ResearchLab.Economics.Components

namespace Studies.RobotParts

inductive Part where
  | controller
  | driver
  | transistor

def need : Part → ℕ
  | .controller => 22
  | .driver => 66
  | .transistor => 132

def budget : Part → ℕ
  | .controller => 2200
  | .driver => 6600
  | .transistor => 13000

/-- Three semiconductor counts for a research robot and invented budgets.
The maximum refers only to these three independent constraints. -/
theorem assembly_limit (n : ℕ) :
    (∀ i, n * need i ≤ budget i) ↔ n ≤ 98 := by
  exact ResearchLab.Economics.tight_component need budget .transistor
    (by intro i; cases i <;> decide) (by intro i; cases i <;> decide) n

end Studies.RobotParts
