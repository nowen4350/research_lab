import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! A survey can estimate intentions and fail to predict later use.
An estimate of a marginal share also leaves joint use ambiguous. -/
namespace ResearchLab.PanelEvidence

/-- Observed intention x, prior m, sampling variance v and prior variance w.
Multiply the usual objective by the product of the variances. -/
noncomputable def loss (m x v w a : ℝ) : ℝ :=
  v*(m-a)^2 + w*(x-a)^2

/-- Completing the square without division also handles an exact measurement. -/
theorem shrink {m x v w p : ℝ} (mean : (v+w)*p = v*m + w*x) (a : ℝ) :
    loss m x v w a - loss m x v w p = (v+w)*(a-p)^2 := by
  unfold loss
  have eq := congrArg (fun z => 2*(a-p)*z) mean
  linarith only [eq]

theorem unique_minimum {m x v w p a : ℝ} (total : 0 < v+w)
    (mean : (v+w)*p = v*m + w*x) (diff : a ≠ p) :
    loss m x v w p < loss m x v w a := by
  have h := mul_pos total (sq_pos_of_ne_zero (sub_ne_zero.mpr diff))
  exact sub_pos.mp ((shrink mean a).symm ▸ h)

/-- With a higher forecast a, only a later outcome above the midpoint helps. -/
theorem crossover {a b : ℝ} (h : b < a) (y : ℝ) :
    (a-y)^2 < (b-y)^2 ↔ a+b < 2*y := by
  have eq : (b-y)^2 - (a-y)^2 = (a-b)*(2*y-(a+b)) := by ring
  rw [← sub_pos,eq,mul_pos_iff_of_pos_left (sub_pos.mpr h),sub_pos]

theorem absolute (a b y : ℝ) :
    -|a-b| ≤ |a-y| - |b-y| ∧ |a-y| - |b-y| ≤ |a-b| := by
  have h := abs_sub_le b a y
  rw [abs_sub_comm b a] at h
  constructor <;> linarith [abs_sub_le a b y]

theorem attained (a b : ℝ) :
    |a-a| - |b-a| = -|a-b| ∧ |a-b| - |b-b| = |a-b| := by
  rw [abs_sub_comm b a]
  simp

/-- Extremize difference of squares jointly over a common missing outcome.
Choosing two different outcomes for the same cell would overstate uncertainty. -/
theorem squared {a b y u : ℝ} (lo : 0 ≤ y) (hi : y ≤ u) :
    let z := a^2-b^2
    let t := (a-u)^2-(b-u)^2
    min z t ≤ (a-y)^2-(b-y)^2 ∧ (a-y)^2-(b-y)^2 ≤ max z t := by
  dsimp
  rcases le_total a b with h|h
  · exact ⟨(min_le_left _ _).trans (by nlinarith [mul_nonneg (sub_nonneg.mpr h) lo]),
           le_trans (by nlinarith [mul_nonneg (sub_nonneg.mpr h) (sub_nonneg.mpr hi)])
             (le_max_right _ _)⟩
  · exact ⟨(min_le_right _ _).trans (by nlinarith [mul_nonneg (sub_nonneg.mpr h) (sub_nonneg.mpr hi)]),
           le_trans (by nlinarith [mul_nonneg (sub_nonneg.mpr h) lo]) (le_max_left _ _)⟩

/-- Nonempty atoms for three binary questions, on one common denominator. -/
def Cells (n a b c u i j k ij ik jk ijk : ℝ) : Prop :=
  0 ≤ i ∧ 0 ≤ j ∧ 0 ≤ k ∧ 0 ≤ ij ∧ 0 ≤ ik ∧ 0 ≤ jk ∧ 0 ≤ ijk ∧
  a = i+ij+ik+ijk ∧ b = j+ij+jk+ijk ∧ c = k+ik+jk+ijk ∧
  u = i+j+k+ij+ik+jk+ijk ∧ u ≤ n

theorem union_bounds {n a b c u i j k ij ik jk ijk : ℝ}
    (h : Cells n a b c u i j k ij ik jk ijk) :
    max a (max b c) ≤ u ∧ u ≤ min n (a+b+c) ∧ 0 ≤ ijk ∧ ijk ≤ min a (min b c) := by
  unfold Cells at h
  rcases h with ⟨_,_,_,_,_,_,_,_,_,_,_,_⟩
  simp only [max_le_iff, le_min_iff]
  repeat' first | constructor | linarith

end ResearchLab.PanelEvidence
