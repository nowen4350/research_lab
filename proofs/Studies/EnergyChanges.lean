import ResearchLab.Economics.Adjustment
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum

namespace Studies.EnergyChanges
open ResearchLab.Adjustment

/- March to November 2026. Integer thousands of barrels after rounding.
Use the bridge as an identity, not a test against an independent source. -/
def useGap (draw : ℤ) : ℤ := 2178302 - 593312 - draw

theorem closed :
    (2553106 : ℤ) - 374804 = 2178302 ∧
    2178302 = (593312 : ℤ) + 461617 + 1123373 := by decide

theorem majority_limit (draw : ℤ) :
    2178302 < 2 * useGap draw ↔ draw < 495839 := by
  have h := majority 2178302 593312 draw (useGap draw) (by unfold useGap; omega)
  omega

theorem count_matters :
    useGap 461617 = 1123373 ∧ useGap (462000+38000) = 1084990 ∧
    2178302 < 2 * useGap 461617 ∧ 2 * useGap 500000 < 2178302 := by decide

theorem not_robust :
    ¬ (∀ d : ℤ, 461617 ≤ d → d ≤ 500000 →
      2178302 < 2 * (2178302 - 593312 - d)) := by
  rw [robust _ _ _ _ (by decide)]
  decide

/- EU LNG in GJ. Two additive reporting gaps, after and before respectively.
Keep the early ratio fixed. Require strict improvement and at least 95%. -/
def improves (added before : Nat) : Prop :=
  (1175238416 + added)*1520503565 > 1344478146*(1356006310 + before)

def recovers (added before : Nat) : Prop :=
  improves added before ∧ 20*(1175238416 + added) ≥ 19*(1356006310 + before)

theorem correction (added : Nat) :
    (improves added 0 ↔ 23785968 ≤ added) ∧
    (recovers added 0 ↔ 112967579 ≤ added) := by
  unfold recovers improves
  omega

theorem reversal_limit (before : Nat) :
    improves 64951200 before ↔ before ≤ 46554778 := by
  unfold improves
  omega

theorem unchanged (added before : Nat) (bound : added ≤ 64951200) :
    ¬ recovers added before := by
  unfold recovers
  omega

/- Korean three-fuel report. Indices in tenths of one percent, last year = 1000.
Even allowing rounding to the nearest 0.1 percentage point, the unit-value
ratio is between 1.845 and 1.850. The composition of the basket can change. -/
def volume : ℕ := 787
def reportedValue : ℕ := 1454

theorem opposite : volume < 1000 ∧ 1000 < reportedValue := by decide

theorem rounded (v q : ℚ)
    (v₁ : reportedValue - (1:ℚ)/2 ≤ v) (v₂ : v ≤ reportedValue + (1:ℚ)/2)
    (q₁ : volume - (1:ℚ)/2 ≤ q) (q₂ : q ≤ volume + (1:ℚ)/2) :
    1845/1000 < v/q ∧ v/q < 1850/1000 := by
  norm_num [volume,reportedValue] at *
  have pos : 0 < q := by linarith
  rw [lt_div_iff₀ pos, div_lt_iff₀ pos]
  constructor <;> linarith

/-- With four equal hypothetical base months, the same aggregate can come
from four slack months or a month exactly at the limit and three slack.
The rule admits separate discretionary adjustments. -/
theorem same_total :
    (∀ n ∈ [volume,volume,volume,volume], n < 1000) ∧
    1000 ∈ [1000,716,716,716] ∧
    (∀ n ∈ [1000,716,716,716], n ≤ 1000) ∧
    [volume,volume,volume,volume].sum = [1000,716,716,716].sum := by
  simp [volume]

end Studies.EnergyChanges
