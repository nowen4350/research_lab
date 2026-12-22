import ResearchLab

-- Fail if a proof starts depending on a postulate or an unfinished proof.
/-- info: 'ResearchLab.oracle_bound' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms ResearchLab.oracle_bound

/-- info: 'ResearchLab.free_information' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms ResearchLab.free_information

/-- info: 'ResearchLab.fee_threshold' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms ResearchLab.fee_threshold
