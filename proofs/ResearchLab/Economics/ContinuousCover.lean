import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! A rival can sustain discounts for a fractional year. Terminal rewards
and opportunity cost accrue in comparable discounted units. -/
namespace ResearchLab.ContinuousCover

noncomputable section

def exposure (years cost prize : ℝ) := min years (prize / cost)

def need (years cost prize burn cash : ℝ) :=
  max 0 (exposure years cost prize * burn - cash)

def vulnerable (years cost prize burn cash line : ℝ) : Prop :=
  ∃ x : ℝ, 0 ≤ x ∧ x ≤ years ∧ x * cost < prize ∧ cash + line < x * burn

variable {y c v b a l : ℝ}

/-- A profitable path can be chosen strictly between the failure time
and the supremum of durations worth buying. -/
theorem protected_iff (hc : 0 < c) (hb : 0 < b) (ha : 0 ≤ a) (hl : 0 ≤ l) :
    ¬ vulnerable y c v b a l ↔ need y c v b a ≤ l := by
  rw [need, max_le_iff, and_iff_right hl, sub_le_iff_le_add, exposure,
    ← le_div_iff₀ hb]
  constructor
  · intro h
    by_contra! bad
    obtain ⟨x,hu,hx⟩ := exists_between bad
    have hn : 0 ≤ (l + a) / b := div_nonneg (add_nonneg hl ha) hb.le
    obtain ⟨hy,hv⟩ := lt_min_iff.mp hx
    exact h ⟨x, hn.trans hu.le, hy.le, (lt_div_iff₀ hc).mp hv,
      by rw [add_comm]; exact (div_lt_iff₀ hb).mp hu⟩
  · rintro h ⟨x,_,hy,hv,ha'⟩
    have xu := le_min hy ((lt_div_iff₀ hc).mpr hv).le
    have := (le_div_iff₀ hb).mp (xu.trans h)
    linarith

/-- If a time grid leaves less than or exactly one tick of duration
unused, the liquidity correction is at most the burn for that tick. -/
theorem rounding (g step : ℝ) (hb : 0 ≤ b)
    (lo : g ≤ exposure y c v) (hi : exposure y c v ≤ g + step) :
    let discrete := max 0 (g * b - a)
    discrete ≤ need y c v b a ∧ need y c v b a ≤ discrete + step * b := by
  have p := mul_le_mul_of_nonneg_right lo hb
  have q := mul_le_mul_of_nonneg_right hi hb
  rw [add_mul] at q
  dsimp only [need]
  have hw : 0 ≤ step * b := by linarith
  constructor
  · exact max_le_max le_rfl (by linarith)
  · exact max_le (add_nonneg (le_max_left _ _) hw) (by
      have := le_max_right (0:ℝ) (g*b-a)
      linarith)

end
end ResearchLab.ContinuousCover
