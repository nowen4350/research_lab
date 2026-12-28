import ResearchLab.Economics.TwoMarkets

/-! Individual installations by user market. The first four years use the
rounded IFR outlook from slides 22–23 as *assumed* limits. The last period
is a variable common pool. The retained fleets are hypotheses. -/
namespace Studies.RobotFleet
open ResearchLab.TwoMarkets

def regional (a b : Nat) : Room := ⟨a, b, a+b, by omega, by omega, by omega⟩

def shared (k : Nat) : Room := ⟨k, k, k, Nat.le_refl _, Nat.le_refl _, by omega⟩

def regions (k : Nat) := [
  regional 508000 58000, regional 551000 64000,
  regional 585000 59000, regional 640000 62000, shared k]

def worldwide (k : Nat) := [
  shared 655000, shared 711000, shared 744000, shared 806000, shared k]

/-- Minimum common pool, after allowing each side the whole of its region.
The two targets can be reached together exactly above this threshold. -/
theorem regional_iff (c u k : Nat) :
    schedule (regions k) (5000000 - c) (1000000 - u) ↔
    (5000000 - c - 2284000) + (1000000 - u - 243000) ≤ k := by
  simp only [schedule_iff, fits, regions, total, add, shared, regional]
  omega

/-- Remove geography altogether, allowing either buyer every slot.
This also tests arbitrary alternative national targets after retirements. -/
theorem global_iff (x y k : Nat) :
    schedule (worldwide k) x y ↔ x + y ≤ 2916000 + k := by
  simp only [schedule_iff, fits, worldwide, total, add, shared]
  omega

/-- Even with every existing machine retained, allocating the full world
outlook to the US for four years would still require this last-year jump. -/
theorem us_five (u k : Nat) (survive : u ≤ 408467)
    (hit : schedule (worldwide k) 0 (5000000-u)) : 1675533 ≤ k := by
  rw [global_iff] at hit
  omega

end Studies.RobotFleet
