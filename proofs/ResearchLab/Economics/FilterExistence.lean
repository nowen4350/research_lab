import ResearchLab.Economics.FilterFlow
import Mathlib.Analysis.ODE.ExistUnique

/-! Existence on the full horizon by a bounded extension of the Riccati field. -/
noncomputable section
namespace ResearchLab.FilterFlow
open Set
variable {u : ℝ → ℝ}

def clip (x : ℝ) := min 4 (max 0 x)
def field (u : ℝ → ℝ) (t x : ℝ) := min 16 (max 0 (u t)) - clip x ^ 2

theorem clip_bounds (x : ℝ) : 0 ≤ clip x ∧ clip x ≤ 4 := by
  unfold clip
  exact ⟨le_min (by norm_num) (le_max_left _ _), min_le_left _ _⟩

theorem clip_lip (x y : ℝ) : |clip x - clip y| ≤ |x - y| := by
  have step (a b : ℝ) (le : a ≤ b) : |clip a - clip b| ≤ |a-b| := by
    have cmp : clip a ≤ clip b := min_le_min le_rfl (max_le_max le_rfl le)
    rw [abs_of_nonpos (sub_nonpos.mpr cmp), abs_of_nonpos (sub_nonpos.mpr le)]
    unfold clip
    simp only [min_def, max_def]
    split_ifs <;> linarith
  rcases le_total x y with h|h
  · exact step x y h
  · rw [abs_sub_comm, abs_sub_comm x y]; exact step y x h

theorem exists_path (hu : Continuous u) (range : ∀ t ∈ Day, 0 ≤ u t ∧ u t ≤ 16) :
    ∃ j, Path u j := by
  let t₀ : Icc (-1:ℝ) 2 := ⟨0, by constructor <;> norm_num⟩
  have h : IsPicardLindelof (field u) t₀ 1 32 0 16 8 := by
    constructor
    · intro t _ht
      rw [lipschitzOnWith_iff_dist_le_mul]
      intro x _ y _
      rw [Real.dist_eq, Real.dist_eq]
      have eq : field u t x - field u t y = (clip y - clip x) * (clip y + clip x) := by
        unfold field; ring
      have b := clip_bounds x
      have c := clip_bounds y
      rw [eq, abs_mul, abs_sub_comm (clip y), abs_of_nonneg (by linarith : 0 ≤ clip y + clip x), mul_comm]
      refine mul_le_mul ?_ (clip_lip x y) (abs_nonneg _) (by positivity)
      norm_num
      linarith
    · intro x _
      exact (show Continuous (fun t => field u t x) by unfold field; fun_prop).continuousOn
    · intro t _ x _
      have r : 0 ≤ min 16 (max 0 (u t)) ∧ min 16 (max 0 (u t)) ≤ 16 :=
        ⟨le_min (by norm_num) (le_max_left _ _), min_le_left _ _⟩
      have cb := clip_bounds x
      rw [Real.norm_eq_abs, abs_le]
      have hi : field u t x ≤ 16 := (sub_le_self _ (sq_nonneg _)).trans r.2
      have lo : -(16:ℝ) ≤ field u t x := by
        unfold field
        nlinarith [r.1,cb.1,cb.2]
      have c : ((16 : NNReal) : ℝ) = 16 := by norm_num
      rw [c]
      exact ⟨lo,hi⟩
    · norm_num [t₀]
  obtain ⟨j,h0,law⟩ := h.exists_eq_forall_mem_Icc_hasDerivWithinAt₀
  change j 0 = 1 at h0
  have d (t : ℝ) (ht : t ∈ Day) : HasDerivAt j (field u t (j t)) t := by
    have hi : t ∈ Ioo (-1:ℝ) 2 := by constructor <;> linarith [ht.1,ht.2]
    exact (law t (Ioo_subset_Icc_self hi)).hasDerivAt (Icc_mem_nhds hi.1 hi.2)
  have top (t : ℝ) (ht : t ∈ Day) : j t ≤ 4 := by
    refine Stock.compare_paths (df := fun s => field u s (j s)) (dg := fun _ => 0)
      (g := fun _ => 4) d (fun s _ => hasDerivAt_const s _) (by norm_num [h0]) ?_ t ht
    intro s _ hs
    have eq : clip (j s) = 4 := min_eq_left (le_trans hs (le_max_right _ _))
    unfold field
    rw [eq]
    linarith [min_le_left (16:ℝ) (max 0 (u s))]
  have base (t : ℝ) (ht : t ∈ Day) : free t ≤ j t := by
    refine Stock.compare_paths (df := fun s => -(free s ^ 2)) (dg := fun s => field u s (j s))
      free_deriv d (by simp [free,h0]) ?_ t ht
    intro s hs he
    have less : clip (j s) ≤ free s :=
      le_trans (min_le_right _ _) (max_le (free_pos s hs).le he)
    have hc := (sq_le_sq₀ (clip_bounds _).1 (free_pos s hs).le).mpr less
    unfold field
    have : 0 ≤ min 16 (max 0 (u s)) := le_min (by norm_num) (le_max_left _ _)
    linarith
  have jp (t : ℝ) (ht : t ∈ Day) := lt_of_lt_of_le (free_pos t ht) (base t ht)
  refine ⟨j,h0,jp,?_⟩
  intro t ht
  have e := d t ht
  simpa only [field, clip, max_eq_right (jp t ht).le, min_eq_right (top t ht),
    max_eq_right (range t ht).1, min_eq_right (range t ht).2] using e

end ResearchLab.FilterFlow
