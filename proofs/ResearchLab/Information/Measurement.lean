import Mathlib.Data.Finset.Max
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! A plan fixes an action for every possible observation, including early
stopping. An analyst chooses a plan knowing the error rate and price. -/
noncomputable section
namespace ResearchLab.Information

/-- Conditional gains include the base fees. Exposure is the expected number
of extra fees paid, fixed before the uncertain reading is seen. -/
structure Plan where
  accurate : ℝ
  faulty : ℝ
  exposure : ℝ
  nonneg : 0 ≤ exposure

def Plan.gain (r : Plan) (p fee : ℝ) : ℝ :=
  (1 - p) * r.accurate + p * r.faulty - fee * r.exposure

structure Menu where
  plans : Finset Plan
  available : plans.Nonempty

namespace Menu

def best (m : Menu) (p fee : ℝ) : ℝ :=
  m.plans.sup' m.available (fun r => r.gain p fee)

theorem feasible (m : Menu) {r : Plan} (hr : r ∈ m.plans) (p fee : ℝ) :
    r.gain p fee ≤ m.best p fee :=
  Finset.le_sup' (fun q => q.gain p fee) hr

/-- An affine bound at two endpoints bounds every plan between them.
Re-optimizing the follow-up cannot escape this bound. -/
theorem upper (m : Menu) {u a b k : ℝ}
    (left : m.best 0 0 ≤ a) (right : m.best u 0 ≤ a + u * b)
    (cost : ∀ r ∈ m.plans, k ≤ r.exposure)
    (hu : 0 < u) {p fee : ℝ} (hp : 0 ≤ p) (hpu : p ≤ u) (hf : 0 ≤ fee) :
    m.best p fee ≤ a + p * b - fee * k := by
  apply Finset.sup'_le
  intro r hr
  have h0 := (m.feasible hr 0 0).trans left
  have h1 := (m.feasible hr u 0).trans right
  have hfee := mul_le_mul_of_nonneg_left (cost r hr) hf
  change r.gain p fee ≤ _
  have hmid : r.gain p 0 ≤ a + p * b := by
    apply le_of_mul_le_mul_left _ hu
    unfold Plan.gain at *
    linarith only [mul_le_mul_of_nonneg_left h0 (sub_nonneg.mpr hpu),
      mul_le_mul_of_nonneg_left h1 hp]
  unfold Plan.gain at hmid ⊢
  linarith

/-- If a plan reaches the bound at an interior point, that same plan must
touch it at both endpoints. With equal exposure the bound is exact for
every intermediate error probability and every nonnegative premium. -/
theorem exact_line (m : Menu) {u t a b k : ℝ}
    (left : m.best 0 0 ≤ a) (right : m.best u 0 ≤ a + u * b)
    (touch : a + t * b ≤ m.best t 0) (cost : ∀ r ∈ m.plans, r.exposure = k)
    (ht : 0 < t) (htu : t < u) {p fee : ℝ} (hp : 0 ≤ p) (hpu : p ≤ u) (hf : 0 ≤ fee) :
    m.best p fee = a + p * b - fee * k := by
  refine le_antisymm
    (m.upper left right (fun r hr => (cost r hr).ge) (ht.trans htu) hp hpu hf) ?_
  obtain ⟨r, hr, wins⟩ := m.plans.exists_mem_eq_sup' m.available (fun q => q.gain t 0)
  have h0 := (m.feasible hr 0 0).trans left
  have h1 := (m.feasible hr u 0).trans right
  have hit : a + t * b ≤ r.gain t 0 := touch.trans_eq wins
  refine le_trans ?_ (m.feasible hr p fee)
  unfold Plan.gain at h0 h1 hit ⊢
  have ha : r.accurate = a := by
    apply le_antisymm (by linarith)
    by_contra! h
    linarith only [mul_lt_mul_of_pos_left h (sub_pos.mpr htu),
      mul_le_mul_of_nonneg_left h1 ht.le, mul_le_mul_of_nonneg_left hit (ht.trans htu).le]
  have hb : r.faulty = a + b := by
    apply le_antisymm
    · apply le_of_mul_le_mul_left _ (ht.trans htu)
      rw [ha] at h1
      linarith
    · apply le_of_mul_le_mul_left _ ht
      rw [ha] at hit
      linarith
  rw [ha, hb, cost r hr]
  linarith

end Menu
end ResearchLab.Information
