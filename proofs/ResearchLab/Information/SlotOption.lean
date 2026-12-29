import ResearchLab.Information.JointMove
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Tactic.Ring

/-!
A preparation is chosen now. At a signal it gives the option to take
a lot or pass. Hidden outcomes share one conditional forecast. The
alternative and the chosen preparation face the same opposing value.
No rectangularity of uncertainty across signals or buyers is required.
-/
namespace ResearchLab.SlotOption
open ResearchLab.JointMove

variable {S H : Type} [Fintype S] [Fintype H]

structure Forecast (S H : Type) [Fintype S] [Fintype H] where
  mass : S → H → ℚ
  positive : ∀ s h, 0 ≤ mass s h
  total : ∑ s, ∑ h, mass s h = 1

/-- Positive part AFTER integrating out what cannot be seen at exercise.
The joint masses already incorporate the weight of each signal. -/
def surplus (w : Forecast S H) (gross opposing : S → H → ℚ) : ℚ :=
  ∑ s, max 0 (∑ h, w.mass s h * (gross s h - opposing s h))

theorem can_pass (w : Forecast S H) (x b : S → H → ℚ) : 0 ≤ surplus w x b :=
  Finset.sum_nonneg fun _ _ => le_max_left _ _

variable [DecidableEq S] [DecidableEq H] in
def certain (s : S) (h : H) : Forecast S H where
  mass i j := if i = s then if j = h then 1 else 0 else 0
  positive _ _ := by split_ifs <;> decide
  total := by simp

variable [DecidableEq S] [DecidableEq H] in
theorem at_atom (s : S) (h : H) (x b : S → H → ℚ) :
    surplus (certain s h) x b = max 0 (x s h - b s h) := by
  simp [surplus, certain, ite_mul, Finset.sum_ite_irrel, apply_ite (max (0 : ℚ))]

theorem clipped (θ : Chance) {x y c : ℚ} (hc : 0 ≤ c)
    (h : y - θ.p * x ≤ c) : max 0 y - max 0 x ≤ c := by
  have hx : θ.p * x ≤ max 0 x := by
    calc
      _ ≤ θ.p * max 0 x := mul_le_mul_of_nonneg_left (le_max_right _ _) θ.lo
      _ ≤ 1 * max 0 x := mul_le_mul_of_nonneg_right θ.hi (le_max_left _ _)
      _ = _ := one_mul _
  rw [sub_le_iff_le_add]
  exact max_le (add_nonneg hc (le_max_left _ _)) (by linarith)

/-- A supporting weight per signal can discard much of the rival's
continuation. Only a lower bound is needed, even if both options win.
θ is a certificate coefficient, not a behavioral probability. -/
theorem substitute (w : Forecast S H) (chosen alt opposing lower : S → H → ℚ)
    (θ : S → Chance) (c : ℚ) (hc : 0 ≤ c)
    (sound : ∀ s h, lower s h ≤ opposing s h)
    (support : ∀ s h, alt s h - mix (θ s) (chosen s h) (lower s h) ≤ c) :
    surplus w alt opposing - surplus w chosen opposing ≤ c := by
  unfold surplus
  rw [← Finset.sum_sub_distrib]
  calc
    _ ≤ ∑ s, ∑ h, w.mass s h * c := by
      apply Finset.sum_le_sum
      intro s _
      apply clipped (θ s) (Finset.sum_nonneg fun h _ => mul_nonneg (w.positive s h) hc)
      rw [Finset.mul_sum, ← Finset.sum_sub_distrib]
      apply Finset.sum_le_sum
      intro h _
      have hs := (sub_le_sub_left
        (mix_mono (θ s) (le_refl (chosen s h)) (sound s h)) (alt s h)).trans (support s h)
      refine le_trans (le_of_eq ?_) (mul_le_mul_of_nonneg_left hs (w.positive s h))
      unfold mix
      ring
    _ = c := by simp only [← Finset.sum_mul, w.total, one_mul]

variable {Action World : Type}

/-- Both actions are committed before the world is selected. -/
def Guards (u : Action → World → ℚ) (a : Action) (ε : ℚ) : Prop :=
  ∀ b w, u b w - u a w ≤ ε

/-- This order definition requires no attainment of the suprema. -/
def Minimax (u : Action → World → ℚ) (a : Action) : Prop :=
  ∀ b r, Guards u b r → Guards u a r

/-- Stop when one upper bound separates from one feasible witness
per rival action. Neither the bounds nor the witnesses need be tight. -/
theorem separated {u : Action → World → ℚ} {a : Action} {ε : ℚ}
    (safe : Guards u a ε)
    (witness : ∀ b, b ≠ a → ∃ c w, ε < u c w - u b w) :
    ∀ b, Minimax u b ↔ b = a := by
  intro b
  constructor
  · intro h
    by_contra ne
    obtain ⟨c,w,gt⟩ := witness b ne
    exact (not_lt_of_ge (h a ε safe c w)) gt
  · rintro rfl c r bound
    by_cases e : c = b
    · rwa [← e]
    obtain ⟨d,w,gt⟩ := witness c e
    exact fun x v => (safe x v).trans (gt.le.trans (bound d w))

end ResearchLab.SlotOption
