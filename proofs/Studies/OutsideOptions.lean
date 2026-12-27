import ResearchLab.Economics.Outside
import Mathlib.Tactic.NormNum

namespace Studies.OutsideOptions
open ResearchLab.Outside

/-- One extra service lot has four substitutes worth thirteen in total.
The timing of recourse alone reverses the action. -/
theorem timing :
    units 16 16 12 4 = 4 ∧ optionValue (units 16 16 12 4) 4 3 = 13 ∧
    force 100 100 20 8 (1/4) 13 0 = 0 ∧ ¬demand 100 100 20 8 (1/4) 13 0 ∧
    force 100 100 20 8 (1/4) 13 (3/4*13) = 1/4 := by
  norm_num [force, demand, units, optionValue]

/-- The marginal distributions of response and option value agree.
The joint recovery terms need not. -/
theorem pairing :
    force 100 100 20 8 ((1/10+4/10)/2) (64/2) ((1-1/10)*64/2) = 1/4 ∧
    force 100 100 20 8 ((1/10+4/10)/2) (64/2) ((1-4/10)*64/2) = 0 ∧
    force 100 100 20 8 (1/4) 32 ((1-1/4)*32) = 1/4 := by
  norm_num [force]

/-- At the resistance tie a common hidden state induces concession.
Observing the state first leads to positive exposure in one branch. -/
theorem information :
    force 100 100 20 8 ((1/4+3/4)/2) 0 0 = 0 ∧
    demand 100 100 20 8 (1/2) 0 0 ∧
    (force 100 100 20 8 (1/4) 0 0 + force 100 100 20 8 (3/4) 0 0)/2 = 1/8 := by
  norm_num [force, demand]

end Studies.OutsideOptions
