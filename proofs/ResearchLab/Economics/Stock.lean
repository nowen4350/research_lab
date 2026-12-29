import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Analysis.Calculus.Deriv.Inv
import Mathlib.Analysis.SpecialFunctions.ExpDeriv
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Ring

/-! Compare two candidate paths by testing their derivatives only when they
are in the wrong order. The scalar state is a stock in normalized units. -/
namespace ResearchLab.Stock

open Set
noncomputable section

theorem compare_paths {f g df dg : ℝ → ℝ}
    (hf : ∀ t ∈ Icc (0:ℝ) 1, HasDerivAt f (df t) t)
    (hg : ∀ t ∈ Icc (0:ℝ) 1, HasDerivAt g (dg t) t)
    (initial : f 0 ≤ g 0)
    (slopes : ∀ t ∈ Icc (0:ℝ) 1, g t ≤ f t → df t ≤ dg t)
    (t : ℝ) (ht : t ∈ Icc (0:ℝ) 1) : f t ≤ g t := by
  refine le_of_forall_pos_le_add fun ε hε => ?_
  have h : ∀ s ∈ Icc (0:ℝ) 1, HasDerivAt (fun u => f u - g u) (df s - dg s) s :=
    fun s hs => (hf s hs).sub (hg s hs)
  have hB : ∀ s : ℝ, HasDerivAt (fun u => u * ε) ε s := by
    intro s
    simpa using (hasDerivAt_id' s).mul_const ε
  have fence : f t - g t ≤ t * ε := by
    refine image_le_of_deriv_right_lt_deriv_boundary
      (f := fun u => f u - g u) (f' := fun s => df s - dg s)
      (B' := fun _ => ε) (fun s hs => (h s hs).continuousAt.continuousWithinAt)
      (fun s hs => (h s (Ico_subset_Icc_self hs)).hasDerivWithinAt) ?_ hB ?_ ht
    · simp [initial]
    · intro s hs he
      have hn := mul_nonneg hs.1 hε.le
      exact lt_of_le_of_lt (sub_nonpos.mpr (slopes s (Ico_subset_Icc_self hs) (by linarith))) hε
  linarith [mul_le_mul_of_nonneg_right ht.2 hε.le]

/-- Inventory arriving at rate u and released according to the specified
quadratic rule. Require differentiability on the closed observation window. -/
structure Path (u x : ℝ → ℝ) : Prop where
  start : x 0 = 0
  nonneg : ∀ t ∈ Icc (0:ℝ) 1, 0 ≤ x t
  law : ∀ t ∈ Icc (0:ℝ) 1, HasDerivAt x (u t - x t ^ 2) t

theorem ordered {u v x y : ℝ → ℝ} (hx : Path u x) (hy : Path v y)
    (rates : ∀ t ∈ Icc (0:ℝ) 1, u t ≤ v t) (t : ℝ) (ht : t ∈ Icc (0:ℝ) 1) :
    x t ≤ y t := by
  refine compare_paths (df := fun s => u s - x s ^ 2) (dg := fun s => v s - y s ^ 2)
    hx.law hy.law (by rw [hx.start, hy.start]) ?_ t ht
  intro s hs h
  exact sub_le_sub (rates s hs) (sq_le_sq₀ (hy.nonneg s hs) (hx.nonneg s hs) |>.mpr h)

/-- An explicit constant-rate path witnesses existence in the examples. -/
def exactStock (c t : ℝ) : ℝ :=
  Real.sqrt c * (Real.exp (2 * Real.sqrt c * t) - 1) / (Real.exp (2 * Real.sqrt c * t) + 1)

theorem exists_constant (c : ℝ) (hc : 0 ≤ c) :
    Path (fun _ => c) (exactStock c) := by
  constructor
  · simp [exactStock]
  · intro t ht
    have a := ht.1
    have b := Real.one_le_exp_iff.mpr (show 0 ≤ 2 * Real.sqrt c * t by positivity)
    unfold exactStock
    exact div_nonneg (mul_nonneg (Real.sqrt_nonneg _) (sub_nonneg.mpr b)) (by positivity)
  · intro t _
    have he := ((hasDerivAt_id' t).const_mul (2 * Real.sqrt c)).exp
    have h := (((he.sub_const 1).const_mul (Real.sqrt c)).div (he.add_const 1) (by positivity))
    unfold exactStock
    convert h using 1 <;> try rfl
    have hs := Real.sq_sqrt hc
    have hd : Real.exp (2 * Real.sqrt c * t) + 1 ≠ 0 := by positivity
    field_simp
    linear_combination (Real.exp (Real.sqrt c * 2 * t) + 1)^2 * -hs

end
end ResearchLab.Stock
