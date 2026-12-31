import ResearchLab.Economics.Stock

/-!
The information variable is the reciprocal of a scalar error variance.
Unit process noise and a nonnegative observation rate u give J' = u - J².
Only the deterministic initial value problem is formalized here.
-/
noncomputable section
namespace ResearchLab.FilterFlow
open Set

abbrev Day := Icc (0:ℝ) 1

structure Path (u j : ℝ → ℝ) : Prop where
  start : j 0 = 1
  pos : ∀ t ∈ Day, 0 < j t
  law : ∀ t ∈ Day, HasDerivAt j (u t - j t ^ 2) t

/-- On any subinterval, compare slopes only where the order could fail. -/
theorem fence {a b : ℝ} {f g df dg : ℝ → ℝ}
    (hf : ∀ t ∈ Icc a b, HasDerivAt f (df t) t)
    (hg : ∀ t ∈ Icc a b, HasDerivAt g (dg t) t)
    (initial : f a ≤ g a)
    (slopes : ∀ t ∈ Icc a b, g t ≤ f t → df t ≤ dg t)
    (t : ℝ) (ht : t ∈ Icc a b) : f t ≤ g t := by
  refine le_of_forall_pos_le_add fun η hη => ?_
  let ε := η / (t-a+1)
  have hta := ht.1
  have hε : 0 < ε := div_pos hη (by linarith)
  have h : ∀ s ∈ Icc a b, HasDerivAt (fun x => f x - g x) (df s - dg s) s :=
    fun s hs => (hf s hs).sub (hg s hs)
  have hB : ∀ s : ℝ, HasDerivAt (fun x => (x-a) * ε) ε s := by
    intro s
    simpa using ((hasDerivAt_id' s).sub_const a).mul_const ε
  have bound : f t - g t ≤ (t-a) * ε := by
    refine image_le_of_deriv_right_lt_deriv_boundary
      (f := fun x => f x - g x) (f' := fun s => df s - dg s)
      (B' := fun _ => ε) (fun s hs => (h s hs).continuousAt.continuousWithinAt)
      (fun s hs => (h s (Ico_subset_Icc_self hs)).hasDerivWithinAt) ?_ hB ?_ ht
    · simpa using sub_nonpos.mpr initial
    · intro s hs he
      have hn := mul_nonneg (sub_nonneg.mpr hs.1) hε.le
      exact lt_of_le_of_lt (sub_nonpos.mpr (slopes s (Ico_subset_Icc_self hs) (by linarith))) hε
  have eq : ε * (t-a+1) = η := div_mul_cancel₀ _ (by linarith)
  nlinarith

variable {u v j k : ℝ → ℝ}

theorem ordered (hj : Path u j) (hk : Path v k) (rates : ∀ t ∈ Day, u t ≤ v t)
    (s : ℝ) (hs : s ∈ Day) : j s ≤ k s := by
  exact Stock.compare_paths (df := fun t => u t - j t ^ 2) (dg := fun t => v t - k t ^ 2)
    hj.law hk.law (by rw [hj.start, hk.start])
    (fun t ht he => sub_le_sub (rates t ht)
      ((sq_le_sq₀ (hk.pos t ht).le (hj.pos t ht).le).mpr he)) s hs

theorem unique (hj : Path u j) (hk : Path u k) : EqOn j k Day :=
  fun t ht => le_antisymm (ordered hj hk (fun _ _ => le_rfl) t ht)
    (ordered hk hj (fun _ _ => le_rfl) t ht)

/-- Translate the information path back to the Kalman–Bucy covariance ODE. -/
theorem variance (hj : Path u j) (t : ℝ) (ht : t ∈ Day) :
    HasDerivAt (fun x => (j x)⁻¹) (1 - u t * (j t)⁻¹ ^ 2) t := by
  have hz := (hj.pos t ht).ne'
  have h := (hj.law t ht).inv hz
  convert h using 1 <;> first | rfl | (field_simp; ring)

def free (t : ℝ) := 1 / (1+t)

theorem free_pos (t : ℝ) (ht : t ∈ Day) : 0 < free t :=
  one_div_pos.mpr (by linarith [ht.1])

theorem free_deriv (t : ℝ) (ht : t ∈ Day) :
    HasDerivAt free (-(free t ^ 2)) t := by
  have hn : 1+t ≠ 0 := by linarith [ht.1]
  unfold free
  simp only [one_div]
  convert ((hasDerivAt_id' t).const_add 1).inv hn using 1 <;>
    first | rfl | simp [inv_pow, div_eq_mul_inv]

end ResearchLab.FilterFlow
