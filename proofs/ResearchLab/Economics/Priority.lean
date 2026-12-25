import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Two customer classes. Fill both at rate f. At most the unfilled input
order and the filled final order can change hands. The next producer
also needs a complement. All amounts are in units of the diverted good. -/
namespace ResearchLab.Priority

def room (i b f : ℚ) : ℚ := min ((1-f)*i) (f*b)

theorem feasible (i b f d : ℚ) :
    f*i+d ≤ i ∧ 0 ≤ f*b-d ↔ d ≤ room i b f := by
  unfold room
  rw [le_min_iff]
  constructor <;> rintro ⟨h,k⟩ <;> constructor <;> linarith

theorem conserve (i b f d : ℚ) :
    (f*i+d) + (f*b-d) = f*(i+b) := by ring

theorem priority (i b f : ℚ) :
    f*i + room i b f = min i (f*(i+b)) := by
  unfold room
  rcases le_total ((1-f)*i) (f*b) with h|h
  · rw [min_eq_left h, min_eq_left (by linarith : i ≤ f*(i+b))]
    ring
  · rw [min_eq_right h, min_eq_right (by linarith : f*(i+b) ≤ i)]
    ring

/-- x inputs have already reached the producer. The remaining complement
can support at most c units in all. A unit of future output is worth
v current final units including the waiting cost. -/
def gain (x c v d : ℚ) : ℚ := v * (min (x+d) c - min x c) - d

def useful (x c limit : ℚ) : ℚ := min limit (max 0 (c-x))

theorem useful_amount (x c d : ℚ) (hd : 0 ≤ d) :
    min (x+d) c - min x c = useful x c d := by
  unfold useful
  by_cases h : c ≤ x
  · rw [min_eq_right (by linarith : c ≤ x+d), min_eq_right h,
      max_eq_left (by linarith : c-x ≤ 0), min_eq_right hd, sub_self]
  rw [max_eq_right (by linarith : 0 ≤ c-x), min_eq_left (by linarith : x ≤ c)]
  by_cases k : x+d ≤ c
  · rw [min_eq_left k, min_eq_left (by linarith : d ≤ c-x)]
    ring
  · rw [min_eq_right (by linarith : c ≤ x+d), min_eq_right (by linarith : c-x ≤ d)]

theorem blocked (x c v d : ℚ) (hd : 0 ≤ d) (h : c ≤ x) : gain x c v d = -d := by
  unfold gain
  rw [useful_amount _ _ _ hd, useful, max_eq_left (by linarith : c-x ≤ 0), min_eq_right hd]
  ring

theorem optimum (x c v limit d : ℚ) (hd : 0 ≤ d) (bound : d ≤ limit) (hv : 1 ≤ v) :
    let u := useful x c limit
    0 ≤ u ∧ u ≤ limit ∧ gain x c v d ≤ gain x c v u := by
  have small : useful x c d ≤ d := min_le_left _ _
  have large : useful x c d ≤ useful x c limit := min_le_min bound le_rfl
  have hn : 0 ≤ useful x c limit := le_min (hd.trans bound) (le_max_left _ _)
  have le : useful x c limit ≤ limit := min_le_left _ _
  have full : useful x c (useful x c limit) = useful x c limit :=
    min_eq_left (min_le_right _ _)
  refine ⟨hn, le, ?_⟩
  unfold gain
  rw [useful_amount _ _ _ hd, useful_amount _ _ _ hn, full]
  nlinarith

theorem wait_cost (x c v d : ℚ) (hd : 0 ≤ d) (hv : v ≤ 1) :
    gain x c v d ≤ 0 := by
  have hn : 0 ≤ useful x c d := le_min hd (le_max_left _ _)
  have le : useful x c d ≤ d := min_le_left _ _
  unfold gain
  rw [useful_amount _ _ _ hd]
  nlinarith

end ResearchLab.Priority
