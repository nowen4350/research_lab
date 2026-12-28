import Std.Tactic

/-! Two markets can use the same annual slots. Count integer deliveries by
a common deadline. Empty slots expire, accepted units survive to the deadline,
and current choices do not change later limits. -/
namespace ResearchLab.TwoMarkets

/-- Effective solo limits and the joint limit for one period. Clip the solo
limits to the joint limit, and the joint limit to the sum, before adding. -/
structure Room where
  left : Nat
  right : Nat
  both : Nat
  first : left ≤ both
  second : right ≤ both
  joint : both ≤ left + right

def fits (r : Room) (x y : Nat) : Prop :=
  x ≤ r.left ∧ y ≤ r.right ∧ x + y ≤ r.both

def add (r s : Room) : Room :=
  ⟨r.left + s.left, r.right + s.right, r.both + s.both,
   Nat.add_le_add r.first s.first, Nat.add_le_add r.second s.second,
   by have := r.joint; have := s.joint; omega⟩

def total : List Room → Room
  | [] => ⟨0, 0, 0, Nat.le_refl _, Nat.le_refl _, Nat.le_refl _⟩
  | r :: rs => add r (total rs)

/-- Assign whole units to each period. A partial order may be left unfilled
only if it is filled in subsequent periods. -/
def schedule : List Room → Nat → Nat → Prop
  | [], x, y => x = 0 ∧ y = 0
  | r :: rs, x, y => ∃ a b, a ≤ x ∧ b ≤ y ∧ fits r a b ∧ schedule rs (x-a) (y-b)

/-- A feasible total always splits. First reserve each minimum the other
period cannot cover. Then fill the first period as far as possible. -/
theorem split_iff (r s : Room) (x y : Nat) :
    (∃ a b, a ≤ x ∧ b ≤ y ∧ fits r a b ∧ fits s (x-a) (y-b)) ↔
      fits (add r s) x y := by
  simp only [fits, add]
  constructor
  · rintro ⟨a,b,ha,hb,⟨_,_,_⟩,_,_,_⟩
    omega
  rintro ⟨hx,hy,hxy⟩
  have h₁ := r.first
  have h₂ := r.second
  have h₃ := r.joint
  have h₄ := s.first
  have h₅ := s.second
  have h₆ := s.joint
  have low : x - s.left + (y - s.right) ≤ r.both := by omega
  have high : x + y ≤ min x r.left + min y r.right + s.both := by omega
  let a := min (min x r.left) (r.both - (y - s.right))
  let b := min (min y r.right) (r.both - a)
  have ha : x - s.left ≤ a := by omega
  have hb : y - s.right ≤ b := by omega
  have used : a + b = min r.both (min x r.left + min y r.right) := by omega
  exact ⟨a, b, by omega, by omega, by omega, by omega⟩

/-- The three necessary cuts are jointly sufficient, for any number of
periods and any ordering of the annual bottlenecks. -/
theorem schedule_iff (rs : List Room) (x y : Nat) :
    schedule rs x y ↔ fits (total rs) x y := by
  induction rs generalizing x y with
  | nil => simp only [schedule, fits, total]; omega
  | cons r rs ih =>
    simp only [schedule, total, ih]
    exact split_iff r (total rs) x y

end ResearchLab.TwoMarkets
