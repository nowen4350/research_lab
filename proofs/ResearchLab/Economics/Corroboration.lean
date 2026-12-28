import ResearchLab.Economics.Exposure

/-! Two reports with a common cause. Known marginal counts are conditional
on the unobserved fact. Both source errors may be arbitrarily dependent. -/
namespace ResearchLab.Corroboration
open ResearchLab.Exposure

/-- Rows are cases with the fact present or absent. Columns are the two flags. -/
structure Row where
  size : Nat
  left : Nat
  right : Nat

def Valid (r : Row) := r.left ≤ r.size ∧ r.right ≤ r.size

def low (r : Row) := r.right - (r.size - r.left)
def high (r : Row) := min r.right r.left
def overlap (r : Row) (x : Nat) := Table r.size r.left r.right x

theorem range_iff {r : Row} (v : Valid r) (x : Nat) :
    overlap r x ↔ low r ≤ x ∧ x ≤ high r := by
  unfold overlap low high
  rw [joint _ _ _ _ v.1, interval]

/-- A count of double flags can be taken without seeing the hidden labels. -/
def compatible (t f : Row) (both x : Nat) :=
  overlap t x ∧ ∃ y, overlap f y ∧ x + y = both

def lower (t f : Row) (both : Nat) := max (low t) (both - high f)
def upper (t f : Row) (both : Nat) := min (high t) (both - low f)

/-- All counts in this interval can be attained, without conditional independence.
The additional lower feasibility check avoids silently clipping a negative range. -/
theorem sharp {t f : Row} (vt : Valid t) (vf : Valid f) (both x : Nat) :
    compatible t f both x ↔ low f ≤ both ∧ lower t f both ≤ x ∧ x ≤ upper t f both := by
  unfold compatible lower upper
  simp only [range_iff vt, range_iff vf]
  constructor
  · rintro ⟨_, y, _, _⟩
    omega
  · intro h
    exact ⟨by omega, both - x, by omega, by omega⟩

/-- An action earns g per true flag pair and loses c per false one.
The rule must be strictly profitable and match a nonempty set of tables. -/
def robust (t f : Row) (both g c : Nat) :=
  (∃ x, compatible t f both x) ∧
    ∀ x, compatible t f both x → c * (both - x) < g * x

theorem robust_iff {t f : Row} (vt : Valid t) (vf : Valid f) (both g c : Nat) :
    robust t f both g c ↔ low f ≤ both ∧ lower t f both ≤ upper t f both ∧
      c * (both - lower t f both) < g * lower t f both := by
  constructor
  · rintro ⟨⟨x, hx⟩, h⟩
    obtain ⟨ok, l, u⟩ := (sharp vt vf both x).mp hx
    exact ⟨ok, Nat.le_trans l u, h _ ((sharp vt vf ..).mpr ⟨ok, le_rfl, Nat.le_trans l u⟩)⟩
  · rintro ⟨ok, lu, h⟩
    refine ⟨⟨_, (sharp vt vf ..).mpr ⟨ok, le_rfl, lu⟩⟩, ?_⟩
    intro x hx
    have l := ((sharp vt vf both x).mp hx).2.1
    exact lt_of_le_of_lt (Nat.mul_le_mul_left c (Nat.sub_le_sub_left l both))
      (lt_of_lt_of_le h (Nat.mul_le_mul_left g l))

end ResearchLab.Corroboration
