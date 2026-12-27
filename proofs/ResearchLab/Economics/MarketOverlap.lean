import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Product amounts on common destinations. Use shares to compare geography
after normalizing each seller, or common units to compare levels. -/

namespace ResearchLab.MarketOverlap
open Finset

variable {ι : Type*} (s : Finset ι) (u c z : ι → ℝ)

def matched : ℝ := ∑ i ∈ s, min (u i) (c i)
def distance : ℝ := ∑ i ∈ s, |u i - c i|

theorem split (a b : ℝ) : 2*min a b + |a-b| = a+b := by
  rcases le_total a b with h|h
  · rw [min_eq_left h, abs_of_nonpos (sub_nonpos.mpr h)]
    ring
  · rw [min_eq_right h, abs_of_nonneg (sub_nonneg.mpr h)]
    ring

theorem accounting : 2 * matched s u c + distance s u c = ∑ i ∈ s, u i + ∑ i ∈ s, c i := by
  unfold matched distance
  rw [mul_sum, ← sum_add_distrib, ← sum_add_distrib]
  exact sum_congr rfl fun i _ => split _ _

theorem normalized (hu : ∑ i ∈ s, u i = 1) (hc : ∑ i ∈ s, c i = 1) :
    matched s u c = 1 - distance s u c / 2 := by
  have h := accounting s u c
  rw [hu,hc] at h
  linarith

theorem triangle : distance s u c ≤ distance s u z + distance s z c := by
  unfold distance
  rw [← sum_add_distrib]
  exact sum_le_sum fun i _ => abs_sub_le (u i) (z i) (c i)

/-- Change in normalized overlap cannot exceed the mass reassigned.
The same conclusion holds for absolute amounts at unchanged total. -/
theorem stability (mass : ∑ i ∈ s, c i = ∑ i ∈ s, z i) :
    |matched s u c - matched s u z| ≤ distance s c z / 2 := by
  have before := accounting s u c
  have after := accounting s u z
  rw [mass] at before
  have h1 := triangle s u c z
  have h2 := triangle s u z c
  have sym : distance s z c = distance s c z :=
    sum_congr rfl fun i _ => abs_sub_comm _ _
  rw [sym] at h1
  exact abs_le.mpr ⟨by linarith, by linarith⟩

theorem ceiling (limit : ι → ℝ) (h : ∀ i ∈ s, c i ≤ limit i) :
    matched s u c ≤ min (∑ i ∈ s, c i) (matched s u limit) := by
  apply le_min
  · exact sum_le_sum fun i _ => min_le_right _ _
  · exact sum_le_sum fun i hi => min_le_min le_rfl (h i hi)

/-- Lower envelope against a particular category's capacity. -/
theorem chord {x threshold r : ℝ} (hx : 0 ≤ x) (hr : x ≤ r) (ht : 0 ≤ threshold) :
    min threshold r * x ≤ min threshold x * r := by
  rcases le_total threshold x with h|h
  · rw [min_eq_left (h.trans hr), min_eq_left h]
    exact mul_le_mul_of_nonneg_left hr ht
  · rw [min_eq_right h, mul_comm x r]
    exact mul_le_mul_of_nonneg_right (min_le_right ..) hx

/-- Compare each future export amount rescaled to its market's starting size.
An increase for the other seller must coincide with a decline here. -/
def shift (a b x y : ℝ) : ℝ := max 0 (min (a-x) (y-b))

theorem positive_iff (a b x y : ℝ) : 0 < shift a b x y ↔ x < a ∧ b < y := by
  simp [shift]

theorem bounded {a b x y : ℝ} (ha : 0 ≤ a) (hx : 0 ≤ x) : shift a b x y ≤ a :=
  max_le ha ((min_le_left _ _).trans (sub_le_self _ hx))

theorem complete {a b market : ℝ} (ha : 0 ≤ a) (fit : a+b ≤ market) :
    shift a b 0 market = a := by
  unfold shift
  rw [sub_zero, min_eq_left (by linarith : a ≤ market-b), max_eq_right ha]

/-- A selection with the largest baseline exposure also maximizes the possible
sum under independent destination limits. The witness puts the whole market
with the other supplier. It need not respect that supplier's global budget. -/
theorem exposure [DecidableEq ι] (b x y market : ι → ℝ) (top : Finset ι)
    (hu : ∀ i ∈ s ∪ top, 0 ≤ u i) (hx : ∀ i ∈ s, 0 ≤ x i)
    (fit : ∀ i ∈ top, u i + b i ≤ market i)
    (order : ∑ i ∈ s, u i ≤ ∑ i ∈ top, u i) :
    (∑ i ∈ s, shift (u i) (b i) (x i) (y i)) ≤
    ∑ i ∈ top, shift (u i) (b i) 0 (market i) := by
  calc
    _ ≤ ∑ i ∈ s, u i := sum_le_sum fun i hi => bounded (hu i (mem_union_left _ hi)) (hx i hi)
    _ ≤ ∑ i ∈ top, u i := order
    _ = _ := sum_congr rfl fun i hi =>
      (complete (hu i (mem_union_right _ hi)) (fit i hi)).symm

/-- A market can still be unresolved, or the objective has selected one of
the two ways to charge it. These are proof cases, not buyer behaviors. -/
inductive Method where
  | unresolved
  | fixed
  | linear

def bill (m : Method) (t x : ℝ) : ℝ :=
  match m with
  | .unresolved => min t x
  | .fixed => t
  | .linear => x

def correction (m : Method) (p t cap : ℝ) : ℝ :=
  match m with
  | .unresolved => min (t-p*cap) 0
  | .fixed => t-p*cap
  | .linear => 0

theorem floor (m : Method) {p t x cap : ℝ}
    (hp : 0 ≤ p ∧ p ≤ 1) (hx : 0 ≤ x ∧ x ≤ cap) :
    p*x + correction m p t cap ≤ bill m t x := by
  have a := mul_le_mul_of_nonneg_left hx.2 hp.1
  have b := mul_le_mul_of_nonneg_right hp.2 hx.1
  cases m
  · change p*x + min (t-p*cap) 0 ≤ min t x
    apply le_min
    · linarith [min_le_left (t-p*cap) 0]
    · linarith [min_le_right (t-p*cap) 0]
  · change p*x + (t-p*cap) ≤ t
    linarith
  · change p*x + 0 ≤ x
    linarith

variable [DecidableEq ι]

/-- Each leaf proposes its own price for the total. Splits cover both charges
regardless of which one is cheaper at the unknown destination amount. -/
inductive Certificate (s : Finset ι) (t cap : ι → ℝ) (total limit : ℝ) :
    (ι → Method) → Prop where
  | leaf (m : ι → Method) (p : ℝ) (hp : 0 ≤ p ∧ p ≤ 1)
      (h : limit ≤ p*total + ∑ i ∈ s, correction (m i) p (t i) (cap i)) :
      Certificate s t cap total limit m
  | branch (m : ι → Method) (d : ι) (hd : m d = .unresolved)
      (a : Certificate s t cap total limit (Function.update m d .fixed))
      (b : Certificate s t cap total limit (Function.update m d .linear)) :
      Certificate s t cap total limit m

theorem sound {t cap x : ι → ℝ} {total limit : ℝ} {m : ι → Method}
    (cert : Certificate s t cap total limit m)
    (hx : ∀ i ∈ s, 0 ≤ x i ∧ x i ≤ cap i) (mass : ∑ i ∈ s, x i = total) :
    limit ≤ ∑ i ∈ s, bill (m i) (t i) (x i) := by
  induction cert with
  | leaf m p hp h =>
    rw [← mass, mul_sum, ← sum_add_distrib] at h
    exact h.trans (sum_le_sum fun i hi => floor _ hp (hx i hi))
  | branch m d hd _ _ ha hb =>
    rcases le_total (t d) (x d) with h|h
    · apply le_trans ha
      apply sum_le_sum
      intro i _
      by_cases same : i = d
      · subst i
        simp [hd, bill, min_eq_left h]
      · simp [same]
    · apply le_trans hb
      apply sum_le_sum
      intro i _
      by_cases same : i = d
      · subst i
        simp [hd, bill, min_eq_right h]
      · simp [same]

theorem verified {t cap x : ι → ℝ} {total limit : ℝ}
    (cert : Certificate s t cap total limit (fun _ => .unresolved))
    (hx : ∀ i ∈ s, 0 ≤ x i ∧ x i ≤ cap i) (mass : ∑ i ∈ s, x i = total) :
    limit ≤ matched s t x :=
  sound s cert hx mass

end ResearchLab.MarketOverlap
