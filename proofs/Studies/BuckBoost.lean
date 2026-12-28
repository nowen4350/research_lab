import ResearchLab.Ramp
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! An ideal inverting buck–boost with a 12 V output magnitude. Voltages in V,
currents in A, frequency in MHz, inductance in µH and effective capacitance in µF. -/
namespace Studies.BuckBoost
open ResearchLab.Ramp

/-- u is the input voltage, i the load, g the off fraction and m the mean current.
f L ≥ 5 controls half swing b g. s runs through the whole off interval. -/
theorem envelope (u i g m f L b s : ℝ)
    (ul : 8 ≤ u) (uh : u ≤ 16) (il : 2 / 5 ≤ i) (ih : i ≤ 6 / 5)
    (hv : (1 - g) * u = g * 12) (hi : g * m = i)
    (hl : 5 ≤ L * f) (ramp : b * (L * f) = 6)
    (sl : 0 ≤ s) (sh : s ≤ 1) :
    1 / 70 ≤ m - b * g ∧ m + b * g ≤ 87 / 25 ∧
    0 ≤ charge (i * (1 - g)) (b * g ^ 2) s ∧
    charge (i * (1 - g)) (b * g ^ 2) s ≤ 18 / 25 := by
  obtain ⟨gl, gh⟩ := fraction_bounds u 12 g (2 / 5) (4 / 7) (by linarith) hv
    (by linarith) (by linarith)
  have gp : 0 < g := by linarith
  have lp : 0 < L * f := by linarith
  have bp : 0 ≤ b := by
    apply le_of_mul_le_mul_right _ lp
    linarith
  have bh : b ≤ 6 / 5 := by
    apply le_of_mul_le_mul_right _ lp
    linarith
  have xh : b * g ^ 2 ≤ 96 / 245 := by
    have g2 : g ^ 2 ≤ 16 / 49 := by nlinarith
    nlinarith only [mul_le_mul bh g2 (sq_nonneg g) (by norm_num)]
  have ih' : i * (1 - g) ≤ 18 / 25 := by
    nlinarith [mul_le_mul ih (show 1 - g ≤ 3 / 5 by linarith) (by linarith) (by norm_num)]
  have q := charge_bounds (i * (1 - g)) (b * g ^ 2) s (18 / 25) sl sh
    (mul_nonneg (by linarith) (by linarith)) ih' (mul_nonneg bp (sq_nonneg g)) (by linarith)
  refine ⟨?_, peak_limit _ _ _ _ _ _ _ _ _ gp gl gh (by norm_num) bh ih hi
    (by norm_num) (by norm_num), q.1, q.2⟩
  apply le_of_mul_le_mul_left _ gp
  nlinarith only [hi, gh, il, xh]

/-- Necessary and sufficient product for a 120 mV capacitive ripple budget
at fixed positive frequency and capacitance. The converse supplies a real
corner of the model, without treating a loose bound as an attainable peak. -/
theorem minimum_bank (f L C b : ℝ) (hf : 0 < f) (hc : 0 < C)
    (hl : 5 ≤ L * f) (ramp : b * (L * f) = 6) :
    (∀ u i g m s : ℝ, 8 ≤ u → u ≤ 16 → 2 / 5 ≤ i → i ≤ 6 / 5 →
      (1 - g) * u = g * 12 → g * m = i → 0 ≤ s → s ≤ 1 →
      charge (i * (1 - g)) (b * g ^ 2) s / (f * C) ≤ 12 / 100) ↔ 6 ≤ f * C := by
  have hfc := mul_pos hf hc
  constructor
  · intro all
    have worst := all 8 (6 / 5) (2 / 5) 3 1 (by norm_num) (by norm_num)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)
    rw [div_le_iff₀ hfc] at worst
    unfold charge at worst
    linarith
  · intro enough u i g m s ul uh il ih hv hi sl sh
    rw [div_le_iff₀ hfc]
    have bound := (envelope u i g m f L b s ul uh il ih hv hi hl ramp sl sh).2.2.2
    linarith

/-- The three extrema occur in the allowed family. Valley and peak need different loads. -/
theorem corners :
    (2 / 5 : ℝ) * 3 = 6 / 5 ∧ (4 / 7 : ℝ) * (7 / 10) = 2 / 5 ∧
    (3 : ℝ) + (6 / 5) * (2 / 5) = 87 / 25 ∧
    (7 / 10 : ℝ) - (6 / 5) * (4 / 7) = 1 / 70 ∧
    charge (6 / 5 * (1 - 2 / 5)) (6 / 5 * (2 / 5) ^ 2) 1 = 18 / 25 := by
  norm_num [charge]

/-- At 16 V and 400 mA, a trial 3 µF capacitor passes the endpoint check
and violates a 120 mV limit within the very same continuous cycle. -/
theorem false_pass :
    let base : ℝ := 2 / 5 * (1 - 4 / 7)
    let x : ℝ := 1 * (4 / 7) ^ 2
    let budget : ℝ := 12 / 100 * (1 / 2 * 3)
    (1 - 4 / 7 : ℝ) * 16 = 4 / 7 * 12 ∧ (4 / 7 : ℝ) * (7 / 10) = 2 / 5 ∧
    (7 / 10 : ℝ) - 4 / 7 > 0 ∧ (1 : ℝ) * (12 * (1 / 2)) = 6 ∧
    charge base x 1 ≤ budget ∧ budget < charge base x (61 / 80) ∧
    ∀ s : ℝ, charge base x s ≤ charge base x (61 / 80) := by
  dsimp
  refine ⟨by norm_num, by norm_num, by norm_num, by norm_num, by norm_num [charge],
    by norm_num [charge], ?_⟩
  exact (early_peak _ _ _ (by norm_num) (by norm_num) (by norm_num)).2.2.2

/-- When current reaches zero and rests, the delivery fraction h need not
equal the whole off fraction. Then b*h^2 = i, so duty drops out at fixed h. -/
theorem zero_valley (i h : ℝ) (ip : 0 < i) (hl : 0 < h) (hh : h ≤ 1) :
    let p := 1 - h / 2
    charge (i * (1 - h)) i p = i * (1 - h / 2) ^ 2 ∧
    ∀ s : ℝ, charge (i * (1 - h)) i s ≤ charge (i * (1 - h)) i p := by
  dsimp
  constructor
  · unfold charge
    ring
  · exact (early_peak (i * (1 - h)) i (1 - h / 2)
      (mul_nonneg ip.le (by linarith)) (by nlinarith) (by ring)).2.2.2

end Studies.BuckBoost
