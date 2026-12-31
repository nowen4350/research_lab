import ResearchLab.Economics.FilterSeries

/-! Check a quartic ramp with exact integer arithmetic. -/
noncomputable section
namespace ResearchLab.FilterRamp
open FilterFlow FilterSeries

def rate (n d : ℕ) (t : ℝ) := n / (d:ℝ) * (t+t^2)^2

def product (p : Poly) := 0 :: 0 :: add p (0 :: add (scale 2 p) (0 :: p))

theorem product_eq (p : Poly) (t : ℝ) : val (product p) t = (t+t^2)^2 * val p t := by
  simp [product,val,val_add,val_scale]
  ring

structure Witness where
  a : ℕ
  tail : Poly
  residual : Poly

def poly (w : Witness) := w.a :: w.a :: w.tail

abbrev Valid (w : Witness) (n d T : ℕ) :=
  0 < w.a ∧ 0 < d ∧ 0 < T ∧
  scale n (product (poly w)) = add (scale d (diff (diff (poly w)))) w.residual ∧
  T * w.residual.sum ≤ d * w.a

variable {w : Witness} {n d T : ℕ} {j : ℝ → ℝ}

theorem certified (ok : Valid w n d T) (h : FilterFlow.Path (rate n d) j)
    (t : ℝ) (ht : t ∈ Day) :
    ratio (poly w) t ≤ j t ∧ j t ≤ ratio (poly w) t + 1/(T:ℝ) := by
  obtain ⟨ha,hd,hT,eq,sz⟩ := ok
  have hp (x : ℝ) (hx : x ∈ Day) : (w.a:ℝ) ≤ val (poly w) x := by
    rw [poly,val]
    exact le_add_of_nonneg_right (mul_nonneg hx.1 (bounded _ _ hx).1)
  have hpos : (0:ℝ) < w.a := by exact_mod_cast ha
  refine enclose h (fun x hx => hpos.trans_le (hp x hx)) ?_ (by positivity) ?_ t ht
  · simp [ratio,poly,diff,val_add,val,hpos.ne']
  intro x hx
  have hv := congrArg (fun p => val p x) eq
  rw [val_scale, product_eq, val_add,val_scale] at hv
  have err : rate n d x * val (poly w) x - val (diff (diff (poly w))) x =
      val w.residual x / (d:ℝ) := by
    unfold rate
    field_simp
    linarith
  change 0 ≤ _ ∧ _ ≤ _
  rw [err]
  have hb := bounded w.residual x hx
  refine ⟨div_nonneg hb.1 (by positivity), ?_⟩
  have sz' : (T:ℝ) * w.residual.sum ≤ (d:ℝ) * w.a := by exact_mod_cast sz
  have l := mul_le_mul_of_nonneg_left hb.2 (Nat.cast_nonneg T : (0:ℝ) ≤ T)
  have r := mul_le_mul_of_nonneg_left (hp x hx) (Nat.cast_nonneg d : (0:ℝ) ≤ d)
  field_simp
  linarith

/-- The comparisons also require a positive evaluation denominator. -/
abbrev Above (w : Witness) (x y a b : ℕ) :=
  0 < y ∧ 0 < b ∧ 0 < atRat x y (poly w) ∧
  a * atRat x y (poly w) ≤ atRat x y (diff (poly w)) * b

abbrev Below (w : Witness) (x y a b : ℕ) :=
  0 < y ∧ 0 < b ∧ 0 < atRat x y (poly w) ∧
  atRat x y (diff (poly w)) * b ≤ a * atRat x y (poly w)

theorem lower {x y a b : ℕ} (ok : Valid w n d T) (chk : Above w x y a b)
    (h : FilterFlow.Path (rate n d) j) (ht : (x:ℝ)/y ∈ Day) : (a:ℝ)/b ≤ j (x/y) := by
  refine le_trans ?_ (certified ok h _ ht).1
  obtain ⟨hy,hb,hp,cmp⟩ := chk
  rw [ratio_rat _ _ _ hy, div_le_div_iff₀ (by positivity) (by positivity)]
  exact_mod_cast cmp

theorem upper {x y a b : ℕ} (ok : Valid w n d T) (chk : Below w x y a b)
    (h : FilterFlow.Path (rate n d) j) (ht : (x:ℝ)/y ∈ Day) :
    j (x/y) ≤ (a:ℝ)/b + 1/(T:ℝ) := by
  refine le_trans (certified ok h _ ht).2 (add_le_add ?_ le_rfl)
  obtain ⟨hy,hb,hp,cmp⟩ := chk
  rw [ratio_rat _ _ _ hy, div_le_div_iff₀ (by positivity) (by positivity)]
  exact_mod_cast cmp

/-- One interior check suffices for a nondecreasing rate. The small slack δ
pays for placing the check just after the threshold crossing. -/
theorem one_check {u : ℝ → ℝ} {c l δ : ℝ} (h : FilterFlow.Path u j)
    (hm : MonotoneOn u Day) (hc : c ∈ Day) (hl : 0 < l)
    (rise : l^2 ≤ u c) (near : u c ≤ l^2 + δ) (pass : l + δ < j c) :
    ∀ t ∈ Day, l ≤ j t := by
  have hδ : 0 ≤ δ := by linarith
  intro t ht
  rcases le_total t c with he|he
  · by_contra! low
    have hsub (s : ℝ) (hs : s ∈ Set.Icc t c) : s ∈ Day :=
      ⟨ht.1.trans hs.1, hs.2.trans hc.2⟩
    have d (s : ℝ) (_ : s ∈ Set.Icc t c) :
        HasDerivAt (fun x => l + (x-t)*δ) δ s := by
      simpa using (((hasDerivAt_id' s).sub_const t).mul_const δ).const_add l
    have bd : j c ≤ l + (c-t)*δ := by
      refine fence (df := fun x => u x - j x ^ 2) (dg := fun _ => δ)
        (fun s hs => h.law s (hsub s hs)) d (by simpa using low.le) ?_ c ⟨he,le_rfl⟩
      intro s hs hsj
      have ls : l ≤ j s := le_trans (le_add_of_nonneg_right
        (mul_nonneg (sub_nonneg.mpr hs.1) hδ)) hsj
      linarith [hm (hsub s hs) hc hs.2, (sq_le_sq₀ hl.le (h.pos s (hsub s hs)).le).mpr ls]
    linarith [mul_le_of_le_one_left hδ (by linarith [ht.1,hc.2] : c-t ≤ 1)]
  · have hsub (s : ℝ) (hs : s ∈ Set.Icc c 1) : s ∈ Day :=
      ⟨hc.1.trans hs.1,hs.2⟩
    refine fence (f := fun _ => l) (df := fun _ => 0) (dg := fun x => u x - j x ^ 2)
      (fun s _ => hasDerivAt_const s _) (fun s hs => h.law s (hsub s hs)) (by linarith)
      ?_ t ⟨he,ht.2⟩
    intro s hs hsj
    linarith [hm hc (hsub s hs) hs.1, (sq_le_sq₀ (h.pos s (hsub s hs)).le hl.le).mpr hsj]

end ResearchLab.FilterRamp
