import ResearchLab.Economics.FilterFlow

/-!
Integer polynomial certificates for scalar information paths.
An external program can suggest any numerator p and remainder e.
Only the polynomial identity, positivity and the size of e matter.
-/
noncomputable section
namespace ResearchLab.FilterSeries
open FilterFlow

abbrev Poly := List ℕ

def val : Poly → ℝ → ℝ
  | [], _ => 0
  | a :: p, t => a + t * val p t

def add : Poly → Poly → Poly
  | [], q => q
  | a :: p, [] => a :: p
  | a :: p, b :: q => (a+b) :: add p q

def scale (k : ℕ) (p : Poly) := p.map (k * ·)

/-- Keep one trailing zero so that p and its derivative share a denominator. -/
def diff : Poly → Poly
  | [] => []
  | _ :: p => add p (0 :: diff p)

theorem val_add (p q : Poly) (t : ℝ) : val (add p q) t = val p t + val q t := by
  induction p generalizing q with
  | nil => simp [add,val]
  | cons a p ih =>
    cases q with
    | nil => simp [add,val]
    | cons b q => simp only [add,val,Nat.cast_add,ih]; ring

theorem val_scale (k : ℕ) (p : Poly) (t : ℝ) : val (scale k p) t = k * val p t := by
  unfold scale
  induction p with
  | nil => simp [val]
  | cons a p ih => simp only [List.map_cons,val,Nat.cast_mul,ih]; ring

theorem diff_length (p : Poly) : (diff p).length = p.length := by
  have size (l r : Poly) : (add l r).length = max l.length r.length := by
    induction l generalizing r with
    | nil => simp [add]
    | cons a l ih => cases r <;> simp [add,ih]
  induction p with
  | nil => rfl
  | cons a p ih => simp [diff,size,ih]

theorem deriv_val (p : Poly) (t : ℝ) : HasDerivAt (val p) (val (diff p) t) t := by
  induction p with
  | nil => exact hasDerivAt_const _ _
  | cons a p ih =>
    have h := ((hasDerivAt_id' t).mul ih).const_add (a:ℝ)
    rw [diff, val_add, val, Nat.cast_zero, zero_add]
    rw [one_mul] at h
    exact h

theorem bounded (p : Poly) (t : ℝ) (ht : t ∈ Day) : 0 ≤ val p t ∧ val p t ≤ p.sum := by
  induction p with
  | nil => simp [val]
  | cons a p ih =>
    simp only [val,List.sum_cons,Nat.cast_add]
    exact ⟨add_nonneg (Nat.cast_nonneg _) (mul_nonneg ht.1 ih.1),
      add_le_add le_rfl ((mul_le_of_le_one_left ih.1 ht.2).trans ih.2)⟩

/-- Horner evaluation at n/d, scaled by d^length. -/
def atRat (n d : ℕ) : Poly → ℕ
  | [] => 0
  | a :: p => a*d^(p.length+1) + n*atRat n d p

theorem eval_rat (p : Poly) (n d : ℕ) (hd : 0 < d) :
    (atRat n d p : ℝ) = val p (n/d) * (d:ℝ)^p.length := by
  have h : (0:ℝ) < d := by exact_mod_cast hd
  induction p with
  | nil => simp [atRat,val]
  | cons a p ih =>
    simp only [atRat,Nat.cast_add,Nat.cast_mul,Nat.cast_pow,ih,val,List.length_cons,pow_succ]
    field_simp

def ratio (p : Poly) (t : ℝ) := val (diff p) t / val p t

theorem ratio_rat (p : Poly) (n d : ℕ) (hd : 0 < d) :
    ratio p (n/d) = (atRat n d (diff p):ℝ) / atRat n d p := by
  rw [eval_rat _ _ _ hd,eval_rat _ _ _ hd,diff_length]
  exact (mul_div_mul_right _ _ (by positivity : (d:ℝ)^p.length ≠ 0)).symm

theorem ratio_deriv (p : Poly) (t : ℝ) (hp : 0 < val p t) :
    HasDerivAt (ratio p) (val (diff (diff p)) t / val p t - ratio p t ^ 2) t := by
  convert (deriv_val (diff p) t).div (deriv_val p t) hp.ne' using 1 <;>
    first | rfl | (unfold ratio; field_simp)

/-- No assumption about how p was found. Its defect controls the entire interval. -/
theorem enclose {p : Poly} {u j : ℝ → ℝ} {ε : ℝ} (h : FilterFlow.Path u j)
    (hp : ∀ t ∈ Day, 0 < val p t) (h0 : ratio p 0 = 1) (hε : 0 ≤ ε)
    (defect : ∀ t ∈ Day, let r := u t * val p t - val (diff (diff p)) t; 0 ≤ r ∧ r ≤ ε * val p t)
    (t : ℝ) (ht : t ∈ Day) : ratio p t ≤ j t ∧ j t ≤ ratio p t + ε := by
  let f := fun s => val (diff (diff p)) s / val p s - ratio p s ^ 2
  have dh (s : ℝ) (hs : s ∈ Day) : HasDerivAt (ratio p) (f s) s :=
    ratio_deriv p s (hp s hs)
  have rp (s : ℝ) (hs : s ∈ Day) : 0 ≤ ratio p s :=
    div_nonneg (bounded _ _ hs).1 (hp s hs).le
  constructor
  · refine Stock.compare_paths (df := f) (dg := fun s => u s - j s ^ 2)
      (g := j) dh h.law (by rw [h0,h.start]) ?_ t ht
    intro s hs he
    exact sub_le_sub ((div_le_iff₀ (hp s hs)).mpr (sub_nonneg.mp (defect s hs).1))
      ((sq_le_sq₀ (h.pos s hs).le (rp s hs)).mpr he)
  · have du (s : ℝ) (hs : s ∈ Day) :
        HasDerivAt (fun x => ratio p x + x * ε) (f s + ε) s := by
      have h' := (dh s hs).add ((hasDerivAt_id' s).mul_const ε)
      rw [one_mul] at h'
      exact h'
    refine le_trans (Stock.compare_paths (df := fun s => u s - j s ^ 2)
      (dg := fun s => f s + ε) h.law du (by simp [h.start,h0]) ?_ t ht)
      (add_le_add le_rfl (mul_le_of_le_one_left hε ht.2))
    intro s hs he
    have cmp : ratio p s ≤ j s := le_trans (le_add_of_nonneg_right (mul_nonneg hs.1 hε)) he
    have sq := (sq_le_sq₀ (rp s hs) (h.pos s hs).le).mpr cmp
    have lo : u s - ε ≤ val (diff (diff p)) s / val p s :=
      (le_div_iff₀ (hp s hs)).mpr (by linarith [(defect s hs).2])
    unfold f
    linarith

end ResearchLab.FilterSeries
