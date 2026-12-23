import Std.Tactic

/-! A shared stock of interchangeable parts. Periods start at zero. Each line
has a lower bound on cumulative allocations in each period. An allocation
cannot be revoked, even if the lower bound falls. -/

namespace ResearchLab.Reserves

def required (gap : Nat → Nat) : Nat → Nat
  | 0 => gap 0
  | t+1 => max (required gap t) (gap (t+1))

def Covers (gap x : Nat → Nat) (last : Nat) : Prop :=
  (∀ t ≤ last, gap t ≤ x t) ∧ (∀ t < last, x t ≤ x (t+1))

def Fits (a b pool : Nat → Nat) (last : Nat) : Prop :=
  ∃ x y, Covers a x last ∧ Covers b y last ∧ ∀ t ≤ last, x t + y t ≤ pool t

theorem covers_required (gap : Nat → Nat) (last : Nat) :
    Covers gap (required gap) last := by
  constructor
  · intro t _
    cases t with
    | zero => exact Nat.le_refl _
    | succ t => exact Nat.le_max_right _ _
  · intro t _
    exact Nat.le_max_left _ _

theorem least {gap x : Nat → Nat} {last : Nat} (h : Covers gap x last) :
    ∀ t ≤ last, required gap t ≤ x t := by
  intro t
  induction t with
  | zero => exact h.1 0
  | succ t ih =>
    intro ht
    rw [required]
    exact Nat.max_le.mpr ⟨Nat.le_trans (ih (by omega)) (h.2 t ht), h.1 _ ht⟩

/-- Check each date against the sum of the two running maxima.
There is no requirement that the shortfalls peak together. -/
theorem fits_iff (a b pool : Nat → Nat) (last : Nat) :
    Fits a b pool last ↔ ∀ t ≤ last, required a t + required b t ≤ pool t := by
  constructor
  · rintro ⟨x, y, hx, hy, h⟩ t ht
    exact Nat.le_trans (Nat.add_le_add (least hx t ht) (least hy t ht)) (h t ht)
  · exact fun h => ⟨_, _, covers_required a last, covers_required b last, h⟩

end ResearchLab.Reserves
