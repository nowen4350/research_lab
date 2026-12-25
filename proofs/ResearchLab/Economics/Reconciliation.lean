import Mathlib.Data.Rat.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Whether several reports can describe one mass under a stated
    error allowance. When the populations differ, do not infer error. -/

namespace ResearchLab.Reconciliation

/-- Deviation measured as a fraction of the report. -/
def agrees (t x q : ℚ) := (1-t)*x ≤ q ∧ q ≤ (1+t)*x

def compatible (t a b : ℚ) := ∃ q, 0 ≤ q ∧ agrees t a q ∧ agrees t b q

theorem possible (a b t : ℚ) (ha : 0 ≤ a) (order : a ≤ b)
    (h : 0 ≤ t) (u : t ≤ 1) :
    compatible t a b ↔ b-a ≤ t*(a+b) := by
  constructor
  · rintro ⟨q,_,⟨_,upper⟩,lower,_⟩
    linarith
  · intro fits
    have hb := ha.trans order
    refine ⟨(1-t)*b,mul_nonneg (sub_nonneg.mpr u) hb,⟨?_,?_⟩,le_rfl,?_⟩
    · exact mul_le_mul_of_nonneg_left order (sub_nonneg.mpr u)
    · linarith
    · linarith [mul_nonneg h hb]

theorem threshold (a b t : ℚ) (ha : 0 ≤ a) (order : a ≤ b)
    (pos : 0 < b) (h : 0 ≤ t) (u : t ≤ 1) :
    compatible t a b ↔ (b-a)/(a+b) ≤ t := by
  rw [possible a b t ha order h u,div_le_iff₀ (add_pos_of_nonneg_of_pos ha pos)]

theorem intervening (a b x q t : ℚ) (h : 0 ≤ t) (u : t ≤ 1)
    (lo : a ≤ x) (hi : x ≤ b) (left : agrees t a q) (right : agrees t b q) :
    agrees t x q :=
  ⟨(mul_le_mul_of_nonneg_left hi (sub_nonneg.mpr u)).trans right.1,
    left.2.trans (mul_le_mul_of_nonneg_left lo (by linarith))⟩

/-- In a hypothetical closed production account, a minimum contained
    material requirement and an optimistic upper bound on known inputs
    imply a lower bound on unrecorded inputs. -/
theorem extra (need known actual other : ℚ) (nonneg : 0 ≤ other)
    (cap : actual ≤ known) (enough : need ≤ actual + other) :
    max 0 (need-known) ≤ other :=
  max_le nonneg (by linarith)

end ResearchLab.Reconciliation
