import Std.Tactic

/-! Conservation for a bill of materials. A stock maps any per-element
weight to the total weight. Indicator weights recover atom counts. -/

namespace ResearchLab.MaterialBalance

abbrev Stock (E : Type) := (E → Nat) → Nat

structure Conversion (E : Type) where
  feed : Stock E
  products : Stock E

variable {E : Type} (r s : Conversion E)

def Balanced : Prop := ∀ w, r.feed w = r.products w

def batch (n : Nat) : Conversion E :=
  ⟨fun w => n * r.feed w, fun w => n * r.products w⟩

def combine : Conversion E :=
  ⟨fun w => r.feed w + s.feed w, fun w => r.products w + s.products w⟩

theorem run (h : Balanced r) (n : Nat) : Balanced (batch r n) := by
  intro w
  exact congrArg (n * ·) (h w)

theorem add (h : Balanced r) (k : Balanced s) : Balanced (combine r s) := by
  intro w
  change r.feed w + s.feed w = r.products w + s.products w
  rw [h w, k w]

/-- Eliminate a shared intermediate from both sides. This counts
external inputs once, even when a chain has many links. -/
theorem cancel (h : Balanced r) (middle : Stock E)
    (input : ∀ w, r.feed w = s.feed w + middle w)
    (output : ∀ w, r.products w = s.products w + middle w) : Balanced s := by
  intro w
  have a := h w
  rw [input,output] at a
  exact Nat.add_right_cancel a

end ResearchLab.MaterialBalance
