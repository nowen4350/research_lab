import Mathlib.Data.Int.Order.Basic
import Mathlib.Tactic.Linarith

/-! Transferring weight between two components changes the margin by the
difference between their advantages times the amount moved. Integer score
and weight units allow exact calculations at the disclosed precision. -/
namespace ResearchLab.Reweight

structure Move (α : Type) where
  src : α
  dst : α
  amount : ℕ

def budget {α : Type} (moves : List (Move α)) : ℤ :=
  (moves.map (fun m => (m.amount : ℤ))).sum

def loss {α : Type} (gap : α → ℤ) (moves : List (Move α)) : ℤ :=
  (moves.map (fun m => m.amount * (gap m.src - gap m.dst))).sum

/-- Allowing moves without a feasibility restriction only enlarges the set
of possible attacks on a ranking. A reversal witness must also be feasible. -/
theorem bound {α : Type} (gap : α → ℤ) (width : ℤ)
    (h : ∀ i j, gap i - gap j ≤ width) (moves : List (Move α)) :
    loss gap moves ≤ budget moves * width := by
  induction moves with
  | nil => simp [loss, budget]
  | cons m ms ih =>
    have step := mul_le_mul_of_nonneg_left (h m.src m.dst) (Int.natCast_nonneg m.amount)
    simp only [loss, budget, List.map_cons, List.sum_cons, add_mul] at ih ⊢
    exact add_le_add step ih

theorem stable {α : Type} (gap : α → ℤ) (width margin : ℤ)
    (h : ∀ i j, gap i - gap j ≤ width) (moves : List (Move α))
    (small : budget moves * width < margin) : 0 < margin - loss gap moves := by
  exact sub_pos.mpr (lt_of_le_of_lt (bound gap width h moves) small)

end ResearchLab.Reweight
