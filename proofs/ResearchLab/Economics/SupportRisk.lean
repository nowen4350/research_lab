import ResearchLab.Economics.Crisis
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Move the revelation of outside support *after* the first choice.
    The two responses and their terminal consequences are unchanged.
    A probability over support is a belief of the chooser. -/

namespace ResearchLab.SupportRisk

open ResearchLab.Crisis

structure Payoffs where
  deal : ℝ
  reduction : ℝ
  solo : ℝ
  penalty : ℝ

noncomputable def fromGame (w : Game) (p : ℤ) : Payoffs :=
  let no := claim w (w.resolve+1) p
  let yes := claim w w.resolve p
  ⟨no, (no : ℝ) - yes, w.solo, w.penalty⟩

variable (z : Payoffs) (q t : ℝ)

noncomputable def peaceful := z.deal - q*z.reduction
noncomputable def armed := z.solo - q*z.penalty
noncomputable def best := max (max 0 (peaceful z q)) (armed z q)
def Escalate : Prop := max 0 (peaceful z q) < armed z q

/-- Only the support branch and the probability of entering it matter.
    The numerical labels for the two costs in fromGame are arbitrary. -/
theorem branches (w : Game) (p e f : ℤ) (yes : e ≤ w.resolve) (no : w.resolve < f) :
    peaceful (fromGame w p) q = (1-q)*(claim w f p : ℝ) + q*(claim w e p : ℝ) ∧
    armed (fromGame w p) q = (1-q)*(conflict w f : ℝ) + q*(conflict w e : ℝ) := by
  have u : backs w e = true := (policy ..).mpr yes
  have v : backs w f = false := Bool.eq_false_iff.mpr (by rw [ne_eq,policy]; omega)
  have a : backs w w.resolve = true := (policy ..).mpr le_rfl
  have b : backs w (w.resolve+1) = false :=
    Bool.eq_false_iff.mpr (by rw [ne_eq,policy]; omega)
  constructor <;>
    simp only [peaceful,armed,fromGame,claim,holds,conflict,u,v,a,b,
      Bool.false_eq_true,if_false,if_true,Int.cast_sub,Int.cast_zero] <;> ring

/-- Force must beat both waiting and a settlement attempt. -/
theorem threshold :
    Escalate z q ↔ q*z.penalty < z.solo ∧
      q*(z.penalty-z.reduction) < z.solo-z.deal := by
  unfold Escalate peaceful armed
  rw [max_lt_iff]
  constructor <;> rintro ⟨_,_⟩ <;> constructor <;> linarith

/-- If the penalty is at least the lost value of peaceful pressure,
    less expected backing preserves any strict incentive for force. -/
theorem monotone (nonneg : 0 ≤ z.penalty) (order : z.reduction ≤ z.penalty)
    (le : t ≤ q) (h : Escalate z q) : Escalate z t := by
  rw [threshold] at h ⊢
  exact ⟨lt_of_le_of_lt (mul_le_mul_of_nonneg_right le nonneg) h.1,
    lt_of_le_of_lt (mul_le_mul_of_nonneg_right le (sub_nonneg.mpr order)) h.2⟩

/-- A reversal from more expected backing requires a larger loss on
    the settlement branch than on the force branch. -/
theorem reversal (nonneg : 0 ≤ z.penalty) (le : t ≤ q) (old : ¬Escalate z t)
    (new : Escalate z q) : z.penalty < z.reduction := by
  exact lt_of_not_ge (fun h => old (monotone z q t nonneg h le new))

/-- Acting with knowledge of the response weakly improves the chooser's value.
    No equilibrium probability of support or invasion is needed. -/
theorem information (lo : 0 ≤ q) (hi : q ≤ 1) :
    best z q ≤ (1-q)*best z 0 + q*best z 1 := by
  have bound (a b : ℝ) (ha : a ≤ best z 0) (hb : b ≤ best z 1) :
      (1-q)*a + q*b ≤ (1-q)*best z 0 + q*best z 1 :=
    add_le_add (mul_le_mul_of_nonneg_left ha (sub_nonneg.mpr hi))
      (mul_le_mul_of_nonneg_left hb lo)
  refine max_le (max_le ?_ ?_) ?_
  · simpa using bound 0 0 (le_max_of_le_left (le_max_left ..))
      (le_max_of_le_left (le_max_left ..))
  · have h := bound (peaceful z 0) (peaceful z 1)
      (le_max_of_le_left (le_max_right ..)) (le_max_of_le_left (le_max_right ..))
    unfold peaceful at h ⊢
    linarith
  · have h := bound (armed z 0) (armed z 1) (le_max_right ..) (le_max_right ..)
    unfold armed at h ⊢
    linarith

end ResearchLab.SupportRisk
