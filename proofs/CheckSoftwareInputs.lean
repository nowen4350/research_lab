import Studies.SoftwareInputs

#print axioms ResearchLab.InputShift.increase_iff
#print axioms ResearchLab.InputShift.feasible_iff
#print axioms ResearchLab.InputShift.any_share
#print axioms Studies.SoftwareInputs.power
#print axioms Studies.SoftwareInputs.programming

example : (19:ℝ)/100 < 25855/130739 ∧ (25855:ℝ)/130739 < 20/100 := by
  norm_num
