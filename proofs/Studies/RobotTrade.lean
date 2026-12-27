import ResearchLab.Economics.Reclassification

namespace Studies.RobotTrade
open ResearchLab.Reclassification

/-- Importer first. The next four columns give the ceiling without
relabeling, the minimum changes to attain the unconstrained ceiling,
that ceiling and the missing count in the import report at that match. -/
def mirror (a b c d : ℕ) : List ℕ :=
  let exactCodes := upper a b c d 0
  let pooled := upper a b c d (a+b)
  [a, b, c, d, exactCodes, pooled - exactCodes, pooled, a+b-pooled]

def comparison : List (String × List ℕ) :=
  [("156", mirror 11511 63742 873 62281), ("842", mirror 30786 9319 908 22479),
   ("supply", [773074, 84209, 196249, 354226, 181099, 19116, 38428])]

/-- All Japanese exports in these two headings can have US import counterparts
if and only if at least 13,160 reported items can switch between headings. -/
theorem minimum (r : ℕ) :
    (∃ x y p q, fits 30786 9319 908 22479 r x y p q ∧ 23387 ≤ x+y+p+q) ↔
      13160 ≤ r := by
  rw [possible]
  omega

theorem unpaired (r x y p q : ℕ) (h : fits 30786 9319 908 22479 r x y p q) :
    x+y+p+q + 16718 ≤ 40105 := by
  have b := limit _ _ _ _ _ _ _ _ _ h
  unfold upper at b
  omega

theorem china (r : ℕ) :
    upper 11511 63742 873 62281 r = 63154 ∧ 75253 - 63154 = 12099 := by
  unfold upper
  omega

/-- Conditional on common units, even allowing all recorded installations and
exports to absorb imports in the US, and any nonnegative other supply. -/
theorem accounting (otherUS : ℕ) :
    123555 ≤ 181099 + otherUS - (38428 + 19116) ∧
    773074 + 84209 - (196249 + 354226) = 306808 := by omega

end Studies.RobotTrade
