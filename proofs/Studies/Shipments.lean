import ResearchLab.Economics.Reserves
import Mathlib.Data.Nat.Basic

namespace Studies.Shipments

open ResearchLab.Reserves

/-- Cumulative year-on-year deficits truncated at zero. Index zero is
    March and nine is December. The missing analogue is actual demand. -/
def sourceGaps : List ℕ :=
  [0, 0, 37214573, 77971667, 95165651, 91687072, 90334521, 91818999, 103644469, 98793838]
def otherGaps : List ℕ :=
  [8048184, 13745984, 8256076, 11086084, 15177668, 17248145, 14338079, 18150507, 19746225, 22782742]
def combinedGaps : List ℕ :=
  [6373020, 11498850, 45470649, 89057751, 110343319, 108935217, 104672600, 109969506, 123390694, 121576580]

def curve (xs : List ℕ) (t : ℕ) := xs[t]?.getD 0

/-- An arbitrary non-decreasing cumulative allocation bounded by k
    is possible exactly when the last running maximum is at most k. -/
theorem reserve (g : ℕ → ℕ) (n k : ℕ) :
    (∃ x, Covers g x n ∧ x n ≤ k) ↔ required g n ≤ k := by
  constructor
  · rintro ⟨x,hx,hk⟩
    exact Nat.le_trans (least hx n le_rfl) hk
  · exact fun h => ⟨_,covers_required g n,h⟩

theorem peaks :
    required (curve sourceGaps) 9 = 103644469 ∧
    required (curve otherGaps) 9 = 22782742 ∧
    required (curve combinedGaps) 9 = 123390694 := by decide

/-- For each period, a single source-flexible stock with perfect
    substitutability can be smaller than two non-returnable allocations. -/
theorem separate (k : ℕ) :
    Fits (curve sourceGaps) (curve otherGaps) (fun _ => k) 9 ↔ 126427211 ≤ k := by
  constructor
  · intro h
    have t := (fits_iff ..).mp h 9 le_rfl
    rw [peaks.1,peaks.2.1] at t
    exact t
  · intro h
    apply (fits_iff ..).mpr
    intro t ht
    have smaller (g : ℕ → ℕ) : required g t ≤ required g 9 := by
      have inc (i j : Nat) (le : i ≤ j) : required g i ≤ required g j := by
        induction j generalizing i with
        | zero =>
          have : i = 0 := by omega
          rw [this]
        | succ j ih =>
          by_cases same : i = j+1
          · rw [same]
          · rw [required]
            exact Nat.le_trans (ih i (by omega)) (Nat.le_max_left _ _)
      exact inc t 9 ht
    have s := Nat.add_le_add (smaller (curve sourceGaps)) (smaller (curve otherGaps))
    rw [peaks.1,peaks.2.1] at s
    exact Nat.le_trans s h

theorem combined (k : ℕ) :
    (∃ x, Covers (curve combinedGaps) x 9 ∧ x 9 ≤ k) ↔ 123390694 ≤ k := by
  rw [reserve,peaks.2.2]

theorem annual :
    (630466820 : ℕ) < 705817876 ∧
    (705817876 : ℕ)*775397994 < 630466820*883120223 := by decide

end Studies.Shipments
