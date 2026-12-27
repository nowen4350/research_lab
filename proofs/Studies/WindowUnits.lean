import ResearchLab.Economics.Replacement

/-! Allocate a common stock budget before the first deadline. Within each
pool, units carry across dates. Between pools there is no substitution. -/

namespace Studies.WindowUnits
open ResearchLab.Replacement

def canFill : List (List Period) → Nat → Prop
  | [], _ => True
  | p :: ps, b => ∃ s ≤ b, missed s p = 0 ∧ canFill ps (b - s)

theorem budget (ps : List (List Period)) (b : Nat) :
    canFill ps b ↔ (ps.map reserve).sum ≤ b := by
  induction ps generalizing b with
  | nil => simp [canFill]
  | cons p ps ih =>
    simp only [canFill, gap, Nat.sub_eq_zero_iff_le, ih, List.map_cons, List.sum_cons]
    constructor
    · rintro ⟨s, hs, h, ht⟩
      omega
    · intro h
      exact ⟨reserve p, by omega, Nat.le_refl _, by omega⟩

/-- In ascending code order, cumulative pairs (2025 target, 2026 receipts)
for April, June and July. CheckWindowUnits reads all 30 cells. -/
def rows : List (List Nat) :=
  [[3903233,3560544,5175697,4596003,5327939,4627625],
   [1498601,1873445,1941300,2414085,2091844,2453754],
   [149704,195232,179399,352306,189506,416755],
   [23373,259194,47787,368437,107195,406517],
   [59263,39672,79309,61552,81951,73380]]

def series (group : List (List Nat)) : List Period :=
  let col := fun (i : Nat) => (group.map fun r => r[i]!).sum
  [⟨col 0, col 1⟩, ⟨col 2 - col 0, col 3 - col 1⟩, ⟨col 4 - col 2, col 5 - col 3⟩]

def pooled := [series rows]
def sizes := series (rows.take 3) :: (rows.drop 3).map fun r => series [r]
def separate := rows.map fun r => series [r]

def thresholds : List Nat :=
  [pooled, sizes, separate].map fun ps => (ps.map reserve).sum

theorem required (b : Nat) :
    canFill pooled b ∧ (canFill sizes b ↔ 130746 ≤ b) ∧
    (canFill separate b ↔ 719905 ≤ b) := by
  rw [budget, budget, budget]
  have hp : (pooled.map reserve).sum = 0 := by decide
  have hm : (sizes.map reserve).sum = 130746 := by decide
  have hs : (separate.map reserve).sum = 719905 := by decide
  simp [hp, hm, hs]

end Studies.WindowUnits
