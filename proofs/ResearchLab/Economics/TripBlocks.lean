import ResearchLab.Economics.FloorMinimum
import ResearchLab.Economics.TripSearch

/-!
An alternative to scanning a sharp prefix. For each fixed X count refill
with the minimum Y. The remaining bill is a linear term plus a quotient.
Solve that problem by the Euclidean algorithm even when the shortest valid
prefix contains billions of positions.
-/
namespace ResearchLab.Trips
namespace Blocks

local instance blockFits (m : Menu) (o : Order) (z : Plan) : Decidable (feasible m o z) := by
  unfold feasible
  infer_instance

variable (m : Menu) (o : Order)

/-- When X is smaller, too many X trips can exhaust the shared trip pool. -/
def upper : Nat :=
  min (min o.trips o.xCap) (if m.a < m.b then
    (m.b * o.trips - o.demand) / (m.b - m.a) else o.trips)

theorem le_upper {x y : Nat} (h : feasible m o (x,y)) : x ≤ upper m o := by
  change x ≤ _ ∧ y ≤ _ ∧ x + y ≤ _ ∧ o.demand ≤ m.a*x + m.b*y at h
  unfold upper
  rw [Nat.le_min, Nat.le_min]
  refine ⟨⟨by omega, h.1⟩, ?_⟩
  split
  · rename_i sm
    have t := Nat.mul_le_mul_left m.b h.2.2.1
    rw [Nat.mul_add] at t
    rw [Nat.le_div_iff_mul_le (Nat.sub_pos_of_lt sm), Nat.mul_comm x, Nat.sub_mul]
    omega
  · omega

/-- Every count from lower through upper is feasible once lower is. -/
theorem between (first : feasible m o (plan m o (lower m o))) {t : Nat}
    (hl : lower m o ≤ t) (hh : t ≤ upper m o) : feasible m o (plan m o t) := by
  unfold upper at hh
  rw [Nat.le_min, Nat.le_min] at hh
  have cap := (ceil_le m.a_pos).mp (Nat.le_trans (Nat.le_max_left _ _) hl)
  have add : m.b * (o.trips - t) + m.b * t = m.b * o.trips := by
    rw [← Nat.mul_add, Nat.sub_add_cancel hh.1.1]
  refine ⟨hh.1.2, (fill_le m o t _).mpr (by omega), ?_, supplies m o t⟩
  suffices fill m o t ≤ o.trips - t by
    change t + fill m o t ≤ o.trips
    omega
  rw [fill_le]
  by_cases sm : m.a < m.b
  · have pool : lower m o + fill m o (lower m o) ≤ o.trips := first.2.2.1
    have h1 := Nat.mul_le_mul_left m.b pool
    rw [Nat.mul_add] at h1
    have h2 := Nat.mul_le_mul_right (lower m o) (Nat.le_of_lt sm)
    have h3 := supplies m o (lower m o)
    have h4 := hh.2
    rw [if_pos sm, Nat.le_div_iff_mul_le (Nat.sub_pos_of_lt sm), Nat.mul_comm t, Nat.sub_mul] at h4
    omega
  · have h1 := Nat.mul_le_mul_right t (Nat.le_of_not_lt sm)
    have h2 := Nat.mul_le_mul_left m.a hl
    have h3 := first.2.2.1
    change lower m o + fill m o (lower m o) ≤ o.trips at h3
    have h4 := Nat.mul_le_mul_left m.b h3
    rw [Nat.mul_add] at h4
    have h5 := supplies m o (lower m o)
    have h6 := Nat.mul_le_mul_right (t-lower m o) (Nat.le_of_not_lt sm)
    rw [Nat.mul_sub, Nat.mul_sub] at h6
    have h7 := Nat.mul_le_mul_left m.b hl
    omega

/-- Beyond this point, X alone already covers demand. -/
def last : Nat := min (upper m o) (o.demand / m.a)

def rule : FloorMinimum.Rule :=
  ⟨m.a, m.b, (o.demand - m.a * last m o) + m.b - 1, -(m.u : Int), m.v, m.b_pos⟩

theorem level_eq {i : Nat} (hi : i ≤ last m o) :
    fill m o (last m o - i) = FloorMinimum.level (rule m o) i := by
  have bound : last m o ≤ o.demand / m.a := Nat.min_le_right _ _
  rw [Nat.le_div_iff_mul_le m.a_pos, Nat.mul_comm] at bound
  have prod := Nat.mul_le_mul_left m.a hi
  have bp := m.b_pos
  simp only [fill, ceilDiv, FloorMinimum.level, rule]
  congr 1
  rw [Nat.mul_sub]
  omega

theorem cost_eq {i : Nat} (hi : i ≤ last m o) :
    (bill m (plan m o (last m o-i)) : Int) =
      FloorMinimum.cost (rule m o) i + (m.u : Int) * last m o := by
  simp only [bill, plan, level_eq m o hi, FloorMinimum.cost]
  change ((m.u * (last m o-i) + m.v * FloorMinimum.level (rule m o) i : Nat) : Int) =
    -(m.u : Int) * i + m.v * FloorMinimum.level (rule m o) i + (m.u : Int) * last m o
  have h : m.u * (last m o-i) + m.u*i = m.u * last m o := by
    rw [← Nat.mul_add, Nat.sub_add_cancel hi]
  rw [Int.neg_mul]
  omega

def interior : Plan :=
  plan m o (last m o - (FloorMinimum.minimize (rule m o) (last m o - lower m o)).val)

theorem inside (first : feasible m o (plan m o (lower m o))) (ok : lower m o ≤ last m o) :
    feasible m o (interior m o) ∧
    ∀ x y, feasible m o (x,y) → x ≤ last m o → bill m (interior m o) ≤ bill m (x,y) := by
  let z := FloorMinimum.minimize (rule m o) (last m o - lower m o)
  have index := z.property.1
  have high : last m o ≤ upper m o := Nat.min_le_left _ _
  change feasible m o (plan m o (last m o-z.val)) ∧ _
  refine ⟨between m o first (by omega) (by omega), ?_⟩
  intro x y h hx
  have low := lower_le m o h
  have win := z.property.2 (last m o-x) (by omega)
  have f1 := cost_eq m o (i := z.val) (by omega)
  have f2 := cost_eq m o (i := last m o-x) (by omega)
  rw [Nat.sub_sub_self hx] at f2
  change bill m (plan m o (last m o-z.val)) ≤ bill m (x,y)
  have save : bill m (plan m o x) ≤ bill m (x,y) :=
    Nat.add_le_add_left (Nat.mul_le_mul_left m.v ((fill_le m o x y).mpr h.2.2.2)) _
  omega

def allX : Plan := (ceilDiv o.demand m.a, 0)

theorem outside (x y : Nat) (h : feasible m o (x,y)) (above : last m o < x) :
    feasible m o (allX m o) ∧ bill m (allX m o) ≤ bill m (x,y) := by
  have hx := le_upper m o h
  unfold last at above
  have e : o.demand / m.a < x := by omega
  rw [Nat.div_lt_iff_lt_mul m.a_pos, Nat.mul_comm] at e
  have le := (ceil_le m.a_pos).mpr (Nat.le_of_lt e)
  have cap : o.demand ≤ m.a * ceilDiv o.demand m.a := (ceil_le m.a_pos).mp (Nat.le_refl _)
  have limit : x + y ≤ o.trips := h.2.2.1
  refine ⟨⟨Nat.le_trans le h.1, Nat.zero_le _, ?_, ?_⟩, ?_⟩
  · change ceilDiv o.demand m.a + 0 ≤ o.trips
    omega
  · simpa only [allX, Nat.mul_zero, Nat.add_zero] using cap
  · have := Nat.mul_le_mul_left m.u le
    simp only [bill, allX, Nat.mul_zero, Nat.add_zero]
    omega

/-- Above the interior interval, compare against the cheapest all-X plan
when available. Return the first feasible plan otherwise. -/
def boundary : Plan :=
  if feasible m o (allX m o) then allX m o else plan m o (lower m o)

def best : Plan :=
  let z := boundary m o
  if lower m o ≤ last m o then
    let w := interior m o
    if bill m w ≤ bill m z then w else z
  else z

theorem best_correct (first : feasible m o (plan m o (lower m o))) :
    correct m o (some (best m o)) := by
  have hb : feasible m o (boundary m o) := by
    unfold boundary
    split
    · assumption
    · exact first
  have above (x y : Nat) (h : feasible m o (x,y)) (high : last m o < x) :
      bill m (boundary m o) ≤ bill m (x,y) := by
    obtain ⟨yes, good⟩ := outside m o x y h high
    rw [boundary, if_pos yes]
    exact good
  unfold best
  by_cases room : lower m o ≤ last m o
  · rw [if_pos room]
    dsimp only
    have w := inside m o first room
    split
    · rename_i le
      refine ⟨w.1, ?_⟩
      rintro ⟨x,y⟩ h
      by_cases mid : x ≤ last m o
      · exact w.2 x y h mid
      · exact Nat.le_trans le (above x y h (by omega))
    · rename_i lt
      refine ⟨hb, ?_⟩
      rintro ⟨x,y⟩ h
      by_cases mid : x ≤ last m o
      · exact Nat.le_trans (by omega) (w.2 x y h mid)
      · exact above x y h (by omega)
  · rw [if_neg room]
    refine ⟨hb, ?_⟩
    rintro ⟨x,y⟩ h
    have lo := lower_le m o h
    exact above x y h (by omega)

theorem absent (h : ¬ feasible m o (plan m o (lower m o))) : correct m o none := by
  rintro ⟨x,y⟩ ok
  exact h (down m o ok (Nat.le_refl _) (lower_le m o ok))

/-- The same interface with no loop over candidate trip counts. -/
def solve : Planner := fun menu order =>
  if h : feasible menu order (plan menu order (lower menu order)) then
    ⟨some (best menu order), best_correct menu order h⟩
  else
    ⟨none, absent menu order h⟩

end Blocks
end ResearchLab.Trips
