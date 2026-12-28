import Studies.Bipeds
open Studies.Bipeds ResearchLab.CopyDeadline

#print axioms Studies.Bipeds.possible_iff
#print axioms Studies.Bipeds.checkpoint

#guard live (installed (budget 100000 100000000)) 9 9 == 102200000
#guard live (installed (budget 100000 100000000)) 9 5 == 99200000
#guard live (installed (budget 100000 11000000)) 14 10 == 97600000
#guard live (installed (budget 125000 11000000)) 14 10 == 100000000
#guard live (installed (budget 1999999 11000000)) 10 10 == 99999994
