import ResearchLab.Economics.TwoDates
import ResearchLab.Economics.MatchCover
import ResearchLab.Economics.Pooling

/-! Conditional compatibility, January to October 2026. Each hypothetical
match uses one Thai sale and one US receipt. No linkage by serial number. -/

namespace Studies.ThaiClock

open ResearchLab.TwoDates

def november : Nat := 199295
def series : List Period :=
  [⟨365136,1017696⟩,⟨750447,1075671⟩,⟨1260156,1032028⟩,⟨1863981,1859765⟩,
    ⟨962352,474936⟩,⟨27323,161382⟩,⟨18301,41569⟩,⟨16307,25421⟩,
    ⟨16319,28507⟩,⟨28005,33635⟩]

theorem monthly_cap (k : Nat) :
    Possible k (quota k november) series ↔ 919 < k :=
  boundary series november 919 (by decide) (by decide) _

/-- In the March to May subset only January to April sales qualify. -/
theorem window :
    1260156 + 1863981 + 962352 = 4086489 ∧
    quota 919 1075671 + quota 919 1032028 + quota 919 1859765 + quota 919 474936 =
    4086489 - 3925 := by decide

open ResearchLab.MatchCover

/-- With 25% of each monthly sale unavailable, the critical US months
are January through May. The precise membership is checked by Python. -/
theorem ceiling_at_three_quarters {I J : Type*} (p : Network I J)
    (x : I → J → Nat) (u : I → Bool) (v : J → Bool)
    (h : Fits p x) (cover : Covers p u v)
    (totals : cost p u v = 4244542 + (5308327 - 5202072)) :
    matched p x + 957530 ≤ 5308327 := by
  have b := ceiling p h cover
  omega

end Studies.ThaiClock

namespace Studies.FiveClasses
open ResearchLab.Replacement

abbrev Series := List (Nat × Nat)

def h3040 : Series :=
  [(284200,9113),(610082,23235),(1048545,43793),(1617717,64864),(989159,83690),
    (46300,13891),(31622,9636),(45125,20755),(29993,19974),(30754,6649)]

def h3060 : Series :=
  [(134213,10352),(384081,26701),(638265,62317),(716886,93416),(497461,80612),
    (43179,18566),(39669,19871),(17660,4973),(23371,6410),(28630,10049)]

def h3080 : Series :=
  [(22490,5063),(41561,5813),(59476,13349),(71705,10909),(89546,7102),
    (67528,2978),(64449,3692),(39253,3152),(29379,3019),(2134,1522)]

def h6000 : Series :=
  [(43788,26734),(48489,39066),(99379,81054),(67538,56785),(55414,45552),
    (53829,15841),(38080,10082),(64321,38688),(81605,61967),(48710,18064)]

def h9000 : Series :=
  [(4829,2631),(14217,12542),(11333,7663),(9293,3731),(12364,5533),
    (9516,4619),(11828,8553),(12640,8538),(12831,7687),(11690,6086)]

def classes : List Series := [h3040,h3060,h3080,h6000,h9000]

def ramp (data : Series) : List Period :=
  let direct : List Period := data.map fun q => ⟨q.1, q.1-q.2⟩
  direct.take 2 ++ (direct.drop 2).map fun t => ⟨t.due, t.arrives + t.arrives/4⟩

theorem stock_each :
    classes.map (fun data => reserve (ramp data)) = [32348,37053,12694,348625,57815] := by
  decide

theorem separate :
    (classes.map (fun data => reserve (ramp data))).sum = 488535 := by
  rw [stock_each]
  decide

/-- For any two classes, given the dated comparison of deliveries.
The joint schedule can always use as little stock as separate schedules. -/
theorem shared (a b total : Series)
    (h : ResearchLab.Pooling.together (ramp a) (ramp b) (ramp total)) :
    reserve (ramp total) ≤ reserve (ramp a) + reserve (ramp b) :=
  ResearchLab.Pooling.subadditive _ _ _ h

end Studies.FiveClasses
