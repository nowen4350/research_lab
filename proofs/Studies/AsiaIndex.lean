import ResearchLab.Economics.Reweight
import Mathlib.Data.Fin.VecNotation

/-! Check the published component scores after rounding, without assuming
that the published weights represent either government's preferences. -/
namespace Studies.AsiaIndex
open ResearchLab.Reweight

/-- Tenths of a score point. Order is the eight rows in the comparison. -/
def gap : Fin 8 → ℤ := ![6, 153, 121, 40, -338, 593, -217, 224]

def weight : Fin 8 → ℕ := ![1750, 1750, 1000, 1000, 1500, 1000, 1000, 1000]

def margin : ℤ := ((List.finRange 8).map (fun i => weight i * gap i)).sum

theorem inputs : margin = 532250 ∧ ((List.finRange 8).map weight).sum = 10000 := by
  decide

theorem spread : ∀ i j, gap i - gap j ≤ 931 := by decide

/-- Even without checking source balances, no smaller integer budget suffices. -/
theorem preserved (moves : List (Move (Fin 8))) (h : budget moves ≤ 571) :
    0 < margin - loss gap moves := by
  apply stable gap 931 margin spread moves
  rw [inputs.1]
  omega

/-- Single feasible transfer from defence networks to economic relationships. -/
theorem reversal : 572 ≤ weight 5 ∧ budget [Move.mk (5 : Fin 8) 4 572] = 572 ∧
    margin - loss gap [Move.mk 5 4 572] = -282 := by decide

end Studies.AsiaIndex
