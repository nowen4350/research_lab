import Studies.ActiveLines

#print axioms ResearchLab.SpatialCost.minimum
#print axioms ResearchLab.SpatialCost.balanced
#print axioms ResearchLab.SpatialCost.single_iff
#print axioms ResearchLab.SpatialCost.coverage_iff
#print axioms Studies.ActiveLines.threshold

example : (4:ℝ)/100 < 2629653/55175228 ∧ (2629653:ℝ)/55175228 < 5/100 := by
  norm_num
