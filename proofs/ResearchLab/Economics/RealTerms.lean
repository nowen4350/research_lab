import Mathlib.Data.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-! Two competitive, tradable services. Available quantities are (k,1).
Equivalent bundles use the baseline (1,1) as unit. Ownership is a
claim to sales. No utility weight is a probability or a price of code. -/
namespace ResearchLab.RealTerms
noncomputable section

def bundle (x y : ℝ) : ℝ := 2*x*y/(x+y)
def bill (k x y : ℝ) : ℝ := x/k^2+y
def stake (k s t : ℝ) : ℝ := (s+k*t)/(1+k)
def receipts (k s t : ℝ) : ℝ := s/k+t
def realIncome (k s t : ℝ) : ℝ := 2*k*(s+k*t)/(1+k)^2

/-- A global certificate for the supporting price 1/k². -/
theorem support {k x y : ℝ} (hk : 0 < k) (hx : 0 ≤ x) (hy : 0 ≤ y) :
    bundle x y ≤ 2*k^2/(1+k)^2 * bill k x y := by
  by_cases h : x+y = 0
  · have ex : x = 0 := by linarith
    have ey : y = 0 := by linarith
    simp [bundle, bill, ex, ey]
  have hp : 0 < x+y := lt_of_le_of_ne (by positivity) (Ne.symm h)
  unfold bundle bill
  field_simp
  nlinarith [sq_nonneg (x-k*y)]

theorem budget {k : ℝ} (hk : 0 < k) (s t : ℝ) :
    bill k (k * stake k s t) (stake k s t) = receipts k s t := by
  unfold bill stake receipts
  field_simp

theorem demand {k s t : ℝ} (hk : 0 < k) (hs : 0 ≤ s) (ht : 0 ≤ t) :
    0 ≤ stake k s t ∧
    bundle (k * stake k s t) (stake k s t) = realIncome k s t := by
  refine ⟨by unfold stake; positivity, ?_⟩
  by_cases h : s+k*t = 0
  · simp [bundle, realIncome, stake, h]
  have hp : 0 < s+k*t := lt_of_le_of_ne (by positivity) (Ne.symm h)
  have hz : 0 < stake k s t := by unfold stake; positivity
  have hd : 0 < k * stake k s t + stake k s t := by positivity
  unfold bundle realIncome
  field_simp
  unfold stake
  field_simp
  ring

theorem optimal {k x y s t : ℝ} (hk : 0 < k) (hx : 0 ≤ x) (hy : 0 ≤ y)
    (canBuy : bill k x y ≤ receipts k s t) :
    bundle x y ≤ realIncome k s t := by
  calc
    _ ≤ _ := support hk hx hy
    _ ≤ 2*k^2/(1+k)^2 * receipts k s t :=
      mul_le_mul_of_nonneg_left canBuy (by positivity)
    _ = _ := by unfold realIncome receipts; field_simp

theorem clearing {k : ℝ} (hk : 0 < k) (s t : ℝ) :
    stake k s t + stake k (1-s) (1-t) = 1 ∧
    k * stake k s t + k * stake k (1-s) (1-t) = k ∧
    realIncome k s t + realIncome k (1-s) (1-t) = bundle k 1 := by
  unfold stake realIncome bundle
  constructor
  · field_simp; ring
  constructor
  · field_simp; ring
  · field_simp; ring

/-- Ownership threshold for an increase from balanced supply. -/
theorem change {k : ℝ} (hk : 0 < k) (s t : ℝ) :
    realIncome k s t - realIncome 1 s t =
    (k-1)*((3*k+1)*t-(k-1)*s) / (2*(1+k)^2) := by
  unfold realIncome
  field_simp
  ring

theorem gains {k : ℝ} (hk : 1 < k) (s t : ℝ) :
    realIncome 1 s t ≤ realIncome k s t ↔ (k-1)*s ≤ (3*k+1)*t := by
  have pos : 0 < k := by linarith
  have h : 0 < k-1 := by linarith
  rw [← sub_nonneg, change pos, le_div_iff₀ (by positivity), zero_mul,
    ← mul_zero (k-1), mul_le_mul_iff_right₀ h, sub_nonneg]

/-- A single coalition could discard some output before a common-price sale.
No ability to discriminate or use any discarded service at home. -/
theorem loss {s t k : ℝ} (h : t < s) (hk : 0 < k) :
    s^2 / (2*(s-t)) - realIncome k s t =
      (s-(s-2*t)*k)^2 / (2*(s-t)*(1+k)^2) := by
  have pos : 0 < s-t := by linarith
  unfold realIncome
  field_simp
  ring

theorem peak {s t k : ℝ} (ht : 0 ≤ t) (h : 2*t < s) (hk : 0 < k) :
    realIncome k s t ≤ realIncome (s/(s-2*t)) s t := by
  have hs : 0 < s := by linarith
  have hp : 0 < s-2*t := by linarith
  have hip : t < s := by linarith
  have hs' : 0 < s-t := by linarith
  have eq := loss hip (show 0 < s/(s-2*t) by positivity)
  rw [mul_div_cancel₀ _ hp.ne', sub_self, zero_pow (by decide : 2 ≠ 0), zero_div] at eq
  have le : 0 ≤ s^2 / (2*(s-t)) - realIncome k s t := by
    rw [loss hip hk]; positivity
  linarith

theorem expanding {s t k j : ℝ} (hs : 0 ≤ s) (h : s ≤ 2*t)
    (hk : 0 < k) (hj : k ≤ j) : realIncome k s t ≤ realIncome j s t := by
  have h₁ : 0 < j := by linarith
  have h₂ : 0 ≤ t := by linarith
  have h₃ : 0 ≤ 2*t-s := by linarith
  have h₄ : 0 ≤ j-k := by linarith
  have gap : realIncome j s t - realIncome k s t =
      2*(j-k)*(s+t*(j+k)+(2*t-s)*k*j)/((1+k)^2*(1+j)^2) := by
    unfold realIncome
    field_simp
    ring
  rw [← sub_nonneg, gap]
  positivity

end
end ResearchLab.RealTerms
