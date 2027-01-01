import ResearchLab.Economics.WorkBand
import ResearchLab.Economics.WorkSignal

/-!
Both sites must reach the same checkpoint q before an exact diagnostic.
The path to that point must be chosen without seeing the hidden response.
The continuation may depend arbitrarily on the diagnostic.
-/
noncomputable section
namespace ResearchLab.WorkGate
open Set CoupledWork WorkResponse WorkSignal

def Gate (q loss : ℝ) : Prop :=
  ∃ a, Route shape 0 0 q q a ∧ ∀ s : ℝ, |s| ≤ 1 →
    ∃ r, Route shape q q 1 1 r ∧ D*|s| + s*(a+r) ≤ loss

def contact (q : ℝ) := (3-2*q)/4
def chord (q t : ℝ) := t*(1-q)*(1-2*q)
def before (q : ℝ) := q*shape q
def suffix (q : ℝ) :=
  (contact q - q)*(shape q + shape (contact q)) - primitive (contact q)
def delay (q : ℝ) := D + before q + suffix q

theorem prefix_bound {q a : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4))
    (p : Route shape 0 0 q q a) : before q ≤ a := by
  let f := fun t => if t ≤ q then shape t else chord q t
  let d := fun _ : ℝ => (1-q)*(1-2*q)
  let area := fun t : ℝ => t^2/2*((1-q)*(1-2*q))
  have low (t : ℝ) (ht : t ∈ UnitI) : chord q t ≤ f t := by
    unfold f
    split_ifs with h
    · unfold chord shape
      linarith [mul_nonneg (mul_nonneg ht.1 (sub_nonneg.mpr h))
        (show 0 ≤ 3-2*t-2*q by linarith [hq.2])]
    · exact le_rfl
  have hs : Support f (chord q) d area := by
    refine ⟨low,?_,?_,?_⟩
    · intro z _ t ht _
      refine le_trans ?_ (low t ht)
      unfold chord d;exact le_of_eq (by ring)
    · intro z _
      convert (((hasDerivAt_id' z).mul_const (1-q)).mul_const (1-2*q)) using 1 <;>
        first | rfl | (unfold d;ring)
    · intro z _
      convert (((hasDerivAt_id' z).pow 2).div_const 2).mul_const ((1-q)*(1-2*q))
        using 1 <;> first | rfl | (unfold chord;ring)
  have eq : EqOn shape f (Icc 0 q) := fun _ ht => (if_pos ht.2).symm
  have l := route_bound hs (p.localize eq le_rfl le_rfl le_rfl le_rfl)
  simp only [potential,le_refl,if_true,side,sub_self,zero_mul,add_zero,area] at l
  unfold before shape
  linarith

/-- The lowered curve touches the true response later than the inspection. -/
theorem suffix_bound {q r : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4))
    (p : Route shape q q 1 1 r) : suffix q ≤ r := by
  let h := contact q
  have le : q ≤ h := by unfold h contact; linarith [hq.2]
  have hi : h < 1 := by unfold h contact; linarith [hq.1]
  let f := fun t => if q ≤ t then shape t else line h t
  have tail (s t : ℝ) (st : s ≤ t) : k h s + slope h s*(t-s) ≤ f t := by
    unfold f
    split_ifs with good
    · exact tangent h s t (by unfold h contact;linarith)
    · have sh : s ≤ h := by linarith
      rw [k,WorkResponse.slope,if_pos sh,if_pos sh]
      unfold line;exact le_of_eq (by ring)
  have hs : Support f (k h) (slope h) (K h) := by
    refine ⟨fun t _ => ?_,fun s _ t _ st => tail s t st,fun t _ => k_deriv h t,
      fun t _ => area_deriv h t⟩
    simpa using tail t t le_rfl
  have eq : EqOn shape f (Icc q 1) := fun _ ht => (if_pos ht.1).symm
  have l := route_bound hs (p.localize eq le_rfl le_rfl le_rfl le_rfl)
  simp only [potential,le_refl,if_true,side,sub_self,zero_mul,add_zero,K,
    if_pos le,if_neg hi.not_ge] at l
  refine le_trans (le_of_eq ?_) l
  unfold suffix lineArea slopeAt h contact shape primitive
  ring

theorem gate_floor {q l : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4)) (g : Gate q l) : delay q ≤ l := by
  obtain ⟨a,p,next⟩ := g
  obtain ⟨r,rp,u⟩ := next 1 (by norm_num)
  rw [abs_one] at u
  unfold delay
  linarith [prefix_bound hq p,suffix_bound hq rp]

theorem after_serial {q : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4)) :
    Route shape q q 1 1 (suffix q) := by
  have m : q ∈ UnitI := ⟨hq.1,by linarith [hq.2]⟩
  have l : q ≤ contact q := by unfold contact;linarith [hq.2]
  have h : contact q ∈ UnitI := ⟨hq.1.trans l,by unfold contact;linarith [hq.1]⟩
  have a := batch shape m h l
  have c := together (fun t _ => primitive_deriv t) h (c := 1) (by norm_num [UnitI]) h.2
  unfold suffix
  simpa [primitive,sub_eq_add_neg] using a.join c

theorem after_joint {q : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4)) :
    Route shape q q 1 1 (D-primitive q) := by
  have m : q ∈ UnitI := ⟨hq.1,by linarith [hq.2]⟩
  have e : (1/4:ℝ) ∈ UnitI := by norm_num [UnitI]
  have a := together (fun t _ => primitive_deriv t) m e hq.2
  have c := batch shape e (c := 1) (by norm_num [UnitI]) e.2
  convert a.join c using 1
  unfold D primitive shape
  ring

theorem delay_formula (q : ℝ) : delay q = D*(1-(1-2*q)^4) - gain q := by
  unfold delay before suffix contact primitive shape D gain
  ring

theorem worst_side {q : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4)) : gain q ≤ delay q := by
  have l : 0 ≤ 1-2*q := by linarith [hq.2]
  have u : 1-2*q ≤ 1 := by linarith [hq.1]
  have bound : (1-2*q)^4 ≤ 1-2*q := by
    simpa using (pow_le_pow_of_le_one l u (by decide : 1 ≤ (4:ℕ)))
  have sq : q^2 ≤ 1/16 := by nlinarith [hq.1,hq.2]
  have lim : gain q ≤ q/16 := by
    unfold gain
    linarith [mul_le_mul_of_nonneg_right sq hq.1, sq_nonneg (q^2)]
  rw [delay_formula];unfold D
  linarith [hq.1]

/-- An optimal prefix is serial. Continue serially to the new contact if
the response is positive, otherwise resume joint work up to one quarter. -/
theorem gate_minimum {q : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4)) :
    IsLeast {l | Gate q l} (delay q) := by
  refine ⟨?_,fun _ g => gate_floor hq g⟩
  have m : q ∈ UnitI := ⟨hq.1,by linarith [hq.2]⟩
  have a : Route shape 0 0 q q (before q) := by
    simpa [before,shape] using batch shape (a := 0) (by norm_num [UnitI]) m hq.1
  have gn : 0 ≤ gain q := mul_nonneg (pow_nonneg m.1 _) (sub_nonneg.mpr m.2)
  refine ⟨_,a,?_⟩
  intro s hs
  rcases le_total 0 s with pos|neg
  · refine ⟨_,after_serial hq,?_⟩
    rw [abs_of_nonneg pos]
    have bd := mul_le_of_le_one_left (gn.trans (worst_side hq)) (abs_le.mp hs).2
    unfold delay at *
    linarith
  · refine ⟨_,after_joint hq,?_⟩
    rw [abs_of_nonpos neg]
    have eq : D*(-s) + s*(before q + (D-primitive q)) = (-s)*gain q := by
      unfold before shape primitive gain;ring
    rw [eq]
    exact (mul_le_of_le_one_left gn (by linarith [(abs_le.mp hs).1])).trans (worst_side hq)

end ResearchLab.WorkGate
