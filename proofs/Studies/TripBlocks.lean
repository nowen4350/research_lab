import ResearchLab.Economics.TripBlocks
import ResearchLab.Economics.TripFraction

/-!
A large falsification case for linear scans. When b*u - a*v = 1 and b ≤ v,
no positive exchange shorter than b exists. The checked program still solves
the original specification with a logarithmic recursion budget.
-/
namespace Studies.TripBlocks

open ResearchLab ResearchLab.Trips

theorem unit_gap (m : Menu) (gap : m.b*m.u = m.a*m.v + 1) (order : m.b ≤ m.v) :
    (findWidth m).val = m.b := by
  have bound (p : Nat) (hp : width m p) : m.b ≤ p := by
    obtain ⟨q, pos, size, price⟩ := hp
    have id : p = m.v*(m.b*q - m.a*p) + m.b*(m.u*p - m.v*q) := by
      rw [Nat.mul_sub, Nat.mul_sub]
      have e : m.b*(m.u*p) = m.v*(m.a*p) + p := by
        rw [← Nat.mul_assoc, gap, Nat.add_mul, Nat.one_mul]
        congr 1
        ac_rfl
      have cancel : m.v * (m.b*q) = m.b * (m.v*q) := by ac_rfl
      have cap := Nat.mul_le_mul_left m.v size
      have := Nat.mul_le_mul_left m.b price
      omega
    have one (x y : Nat) (h : 0 < y) : x ≤ x*y := by
      simpa using Nat.mul_le_mul_left x (show 1 ≤ y from h)
    by_cases s : m.a*p < m.b*q
    · have := one m.v _ (Nat.sub_pos_of_lt s)
      omega
    · have z : m.b*q - m.a*p = 0 := by omega
      rw [z, Nat.mul_zero, Nat.zero_add] at id
      by_cases k : m.u*p - m.v*q = 0
      · rw [k, Nat.mul_zero] at id
        omega
      · have := one m.b (m.u*p - m.v*q) (by omega)
        omega
  exact Nat.le_antisymm ((findWidth m).property.2 _ (default_width m))
    (bound _ (findWidth m).property.1)

/-- Demand = a*w + b*y can be met exactly. A swap to fewer X trips
would require at least the computed width to keep cost from rising. -/
theorem exact_plan (m : Menu) (w y : Nat) (short : w < (findWidth m).val)
    (o : Order) (eq : o.demand = m.a*w + m.b*y) (ok : feasible m o (w,y)) :
    correct m o (some (w,y)) := by
  refine ⟨ok, ?_⟩
  rintro ⟨i,j⟩ h
  have size : o.demand ≤ m.a*i + m.b*j := h.2.2.2
  rw [eq] at size
  change m.u*w + m.v*y ≤ m.u*i + m.v*j
  by_cases less : i < w
  · by_cases better : m.u*i + m.v*j < m.u*w + m.v*y
    · have hw : width m (w-i) := by
        refine ⟨j-y, by omega, ?_, ?_⟩
        · rw [Nat.mul_sub, Nat.mul_sub]
          omega
        · rw [Nat.mul_sub, Nat.mul_sub]
          have := Nat.mul_le_mul_left m.u (Nat.le_of_lt less)
          omega
      have := (findWidth m).property.2 _ hw
      omega
    · omega
  · have inc := Nat.mul_le_mul_left (m.b*m.u) (Nat.le_of_not_lt less)
    have cross := Nat.mul_le_mul_right (i-w) m.ordered
    rw [Nat.mul_sub, Nat.mul_sub] at cross
    have pos := Nat.mul_le_mul_left (m.a*m.v) (Nat.le_of_not_lt less)
    have cash := Nat.mul_le_mul_left m.v size
    rw [Nat.mul_add, Nat.mul_add] at cash
    apply Nat.le_of_mul_le_mul_left _ m.b_pos
    rw [Nat.mul_add, Nat.mul_add]
    simp only [Nat.mul_left_comm m.v m.a, Nat.mul_left_comm m.v m.b,
      ← Nat.mul_assoc] at cash ⊢
    omega

/-- Consecutive Fibonacci numbers chosen to push the two capacity-to-price
ratios close together. The proof uses their actual integer products. -/
def stress : Menu :=
  ⟨3807901929474025356630904134051, 2353412818241252672952597492098,
   6161314747715278029583501626149, 3807901929474025356630904134051,
   by decide, by decide, by decide, by decide, by decide⟩

theorem stress_width : (findWidth stress).val = 2353412818241252672952597492098 :=
  unit_gap stress (by decide) (by decide)

def request : Order :=
  let w := stress.b - 1
  let d := stress.a*w + stress.b*17
  ⟨d,d,d,d⟩

theorem stress_plan : correct stress request (some (stress.b-1,17)) :=
  exact_plan stress _ _ (by rw [stress_width]; decide) request rfl (by unfold feasible; decide)

theorem stress_budget : FloorMinimum.budget (Blocks.rule stress request) ≤ 201 :=
  Nat.le_trans (FloorMinimum.logarithmic _) (by decide)

end Studies.TripBlocks
