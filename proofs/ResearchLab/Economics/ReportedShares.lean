import Mathlib.Data.Finset.Prod
import Mathlib.Data.Finset.Max
import Mathlib.Data.Rat.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum

/-! Test whether rounded shares can refer to one total. The masses are
    treated as exact, the shares and allowance are in percentage points.
    An inconsistent pair certifies failure for the whole finite collection. -/

namespace ResearchLab.ReportedShares

variable {ι : Type*} (s : Finset ι) (a p : ι → ℚ)

/-- The reciprocal scale x measures percentage points per mass unit. -/
def Fits (e x : ℚ) : Prop :=
  ∀ i ∈ s, p i - e ≤ x * a i ∧ x * a i ≤ p i + e

def Common (e : ℚ) : Prop := ∃ d : ℚ, 0 < d ∧ Fits s a p e (100 / d)

theorem inverse (e : ℚ) :
    Common s a p e ↔ ∃ x : ℚ, 0 < x ∧ Fits s a p e x := by
  constructor
  · rintro ⟨d,hd,h⟩
    exact ⟨100 / d,div_pos (by norm_num) hd,h⟩
  · rintro ⟨x,hx,h⟩
    refine ⟨100 / x,div_pos (by norm_num) hx,?_⟩
    rwa [div_div_cancel₀ (by norm_num : (100 : ℚ) ≠ 0)]

def contrast (i j : ι) : ℚ :=
  (p i * a j - p j * a i) / (a i + a j)

theorem cross (i j : ι) (hi : 0 < a i) (hj : 0 < a j) (e : ℚ) :
    contrast a p i j ≤ e ↔ (p i - e) / a i ≤ (p j + e) / a j := by
  rw [contrast,div_le_iff₀ (add_pos hi hj),div_le_div_iff₀ hi hj]
  constructor <;> intro h <;> linarith

theorem threshold (nonempty : s.Nonempty)
    (mass : ∀ i ∈ s, 0 < a i) (share : ∀ i ∈ s, 0 < p i)
    (e : ℚ) (he : 0 ≤ e) :
    Common s a p e ↔ ∀ i ∈ s, ∀ j ∈ s, contrast a p i j ≤ e := by
  rw [inverse]
  constructor
  · rintro ⟨x,_,h⟩ i hi j hj
    rw [cross a p i j (mass i hi) (mass j hj)]
    exact ((div_le_iff₀ (mass i hi)).mpr (h i hi).1).trans
      ((le_div_iff₀ (mass j hj)).mpr (h j hj).2)
  · intro h
    obtain ⟨j,hj,least⟩ := s.exists_min_image (fun k => (p k + e) / a k) nonempty
    refine ⟨(p j + e) / a j,div_pos (add_pos_of_pos_of_nonneg (share j hj) he) (mass j hj),?_⟩
    intro i hi
    exact ⟨(div_le_iff₀ (mass i hi)).mp ((cross a p i j (mass i hi) (mass j hj) e).mp
      (h i hi j hj)),(le_div_iff₀ (mass i hi)).mp (least i hi)⟩

/-- We need only a single pair to witness incompatibility. -/
theorem witness (nonempty : s.Nonempty)
    (mass : ∀ i ∈ s, 0 < a i) (share : ∀ i ∈ s, 0 < p i)
    (e : ℚ) (he : 0 ≤ e) :
    ¬ Common s a p e ↔ ∃ i ∈ s, ∃ j ∈ s, e < contrast a p i j := by
  rw [threshold s a p nonempty mass share e he]
  simp only [not_forall, not_le, exists_prop]

/-- A pair actually attains the least admissible reporting error. -/
theorem least (nonempty : s.Nonempty)
    (mass : ∀ i ∈ s, 0 < a i) (share : ∀ i ∈ s, 0 < p i) :
    ∃ i ∈ s, ∃ j ∈ s,
      Common s a p (contrast a p i j) ∧
      ∀ e : ℚ, 0 ≤ e → Common s a p e → contrast a p i j ≤ e := by
  obtain ⟨u,hu,top⟩ := (s ×ˢ s).exists_max_image (fun k => contrast a p k.1 k.2)
    (nonempty.product nonempty)
  obtain ⟨hi,hj⟩ := Finset.mem_product.mp hu
  have lower : 0 ≤ contrast a p u.1 u.2 := by
    have h := top (u.1,u.1) (Finset.mem_product.mpr ⟨hi,hi⟩)
    simpa [contrast] using h
  refine ⟨u.1,hi,u.2,hj,?_,?_⟩
  · rw [threshold s a p nonempty mass share _ lower]
    exact fun i h j k => top (i,j) (Finset.mem_product.mpr ⟨h,k⟩)
  · intro e he ok
    exact (threshold s a p nonempty mass share e he).mp ok u.1 hi u.2 hj

/-- The denominator can move between years. Invert a single share bound
    only if even its lower endpoint is positive. -/
theorem interval (n r e d : ℚ) (hd : 0 < d) (he : 0 ≤ e) (hr : e < r) :
    (r - e ≤ (100 / d) * n ∧ (100 / d) * n ≤ r + e) ↔
      100*n/(r + e) ≤ d ∧ d ≤ 100*n/(r - e) := by
  rw [div_mul_eq_mul_div,le_div_iff₀ hd,div_le_iff₀ hd,
    div_le_iff₀ (show 0 < r + e by linarith),le_div_iff₀ (sub_pos.mpr hr)]
  constructor <;> rintro ⟨h,k⟩ <;> constructor <;> linarith

end ResearchLab.ReportedShares
