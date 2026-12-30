import ResearchLab.Economics.TripPlanner

/-! Synthetic deliveries. X is the seven-unit vehicle except in the discount case. -/
namespace Studies.TripSearch

open ResearchLab.Trips

def base : Menu := ⟨7, 4, 9, 5, by decide, by decide, by decide, by decide, by decide⟩
def raised : Menu := ⟨7, 4, 10, 5, by decide, by decide, by decide, by decide, by decide⟩
def discount : Menu := ⟨4, 7, 5, 8, by decide, by decide, by decide, by decide, by decide⟩

def order (n : Nat) : Order := ⟨n,5,5,5⟩

theorem allOrders (w : Nat) : (∀ r, covers base r w) ↔ 4 ≤ w := by
  rw [uniform, show (findWidth base).val = 4 by decide]

theorem prices : (findWidth discount).val = 5 ∧ (findWidth raised).val = 1 := by decide

theorem trips : (solve base (order 26)).val = some (2,3) ∧
    (solve base (order 27)).val = some (4,0) ∧
    (solve base (order 36)).val = none := by decide

/-- The extra required unit makes the optimal plan use one fewer trip. -/
theorem switch : correct base (order 26) (some (2,3)) ∧
    correct base (order 27) (some (4,0)) ∧ correct base (order 36) none := by
  rw [← trips.1, ← trips.2.1, ← trips.2.2]
  exact ⟨(solve base _).property, (solve base _).property, (solve base _).property⟩

/-- Pricing or counting the same units is valid only if they can substitute.
Requiring at least one small trip changes the bill for the 27-unit order. -/
theorem reserved : feasible base (order 27) (3,2) ∧ bill base (3,2) = 37 ∧
    ∀ z, feasible base (order 27) z → 1 ≤ z.2 → 37 ≤ bill base z := by
  refine ⟨by decide, by decide, ?_⟩
  rintro ⟨x,y⟩ h need
  simp only [feasible, base, order] at h
  change 1 ≤ y at need
  change 37 ≤ 9 * x + 5 * y
  have split : y = 1 ∨ y = 2 ∨ y = 3 ∨ y = 4 ∨ y = 5 := by omega
  rcases split with rfl | rfl | rfl | rfl | rfl <;> omega

end Studies.TripSearch
