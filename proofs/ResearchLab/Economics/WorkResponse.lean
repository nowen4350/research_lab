import ResearchLab.Economics.WorkClock

/-! A one-parameter family of reciprocal repair rates. This file certifies
the exact set of attainable path scores. The choice of units is separate. -/
noncomputable section
namespace ResearchLab.WorkResponse
open Set CoupledWork

def shape (z : ℝ) := z*(1-z)*(1-2*z)
def primitive (z : ℝ) := z^2*(1-z)^2
def value (s z : ℝ) := rate s shape z
def D : ℝ := 27/256
def gain (h : ℝ) := h^3*(1-h)

theorem shape_deriv (z : ℝ) : HasDerivAt shape (1-6*z+6*z^2) z := by
  have p := hasDerivAt_id' z
  convert (p.mul (p.const_sub 1)).mul ((p.const_mul 2).const_sub 1) using 1 <;>
    first | rfl | (simp only [Pi.mul_apply];ring)

theorem primitive_deriv (z : ℝ) : HasDerivAt primitive (2*shape z) z := by
  have p := hasDerivAt_id' z
  convert (p.pow 2).mul ((p.const_sub 1).pow 2) using 1 <;> first | rfl | (simp only [Pi.pow_apply,shape];ring)

theorem positive {s z : ℝ} (hs : |s| ≤ 1) (hz : z ∈ UnitI) : 0 < value s z := by
  have r : |shape z| ≤ 1/4 := by
    unfold shape
    rw [abs_mul,abs_of_nonneg (mul_nonneg hz.1 (sub_nonneg.mpr hz.2))]
    exact (mul_le_of_le_one_right (mul_nonneg hz.1 (sub_nonneg.mpr hz.2))
      (abs_le.mpr (by constructor <;> linarith [hz.1,hz.2]))).trans
      (by nlinarith [sq_nonneg (z-1/2)])
  have bd := (abs_le.mp (show |s*shape z| ≤ 1/4 by
    rw [abs_mul]; exact (mul_le_of_le_one_left (abs_nonneg _) hs).trans r)).1
  unfold value rate
  linarith [hz.2]

theorem decreasing {s x y : ℝ} (hs : |s| ≤ 1) (hx : x ∈ UnitI) (hy : y ∈ UnitI)
    (le : x ≤ y) : value s y ≤ value s x := by
  let m := 1 - 3*(x+y) + 2*(x^2+x*y+y^2)
  have h : |m| ≤ 1 := by
    unfold m
    rw [abs_le]
    constructor
    · nlinarith [sq_nonneg (x+y-1),sq_nonneg (x-y)]
    · nlinarith [sq_nonneg (x-y),mul_nonneg hx.1 (sub_nonneg.mpr hx.2),
        mul_nonneg hy.1 (sub_nonneg.mpr hy.2)]
  have u : s*m ≤ 1 := (le_abs_self _).trans (by
    rw [abs_mul];exact (mul_le_of_le_one_left (abs_nonneg _) hs).trans h)
  have eq : value s x - value s y = (y-x)*(1-s*m) := by unfold m value rate shape;ring
  exact sub_nonneg.mp (eq.symm ▸ mul_nonneg (sub_nonneg.mpr le) (sub_nonneg.mpr u) :
    0 ≤ value s x - value s y)

def slopeAt (z : ℝ) := 1-6*z+6*z^2
def line (h z : ℝ) := shape h + slopeAt h*(z-h)
def lineArea (h z : ℝ) :=
  primitive h/2 + shape h*(z-h) + slopeAt h*(z-h)^2/2

/-- Replace the cubic to the left of the contact point by its tangent. -/
def k (h z : ℝ) := if z ≤ h then line h z else shape z
def slope (h z : ℝ) := if z ≤ h then slopeAt h else slopeAt z
def K (h z : ℝ) := if z ≤ h then lineArea h z else primitive z/2

theorem glue {p f g : ℝ → ℝ} {c t m : ℝ}
    (l : ∀ z, z ≤ c → p z = f z) (r : ∀ z, c ≤ z → p z = g z)
    (dl : t ≤ c → HasDerivAt f m t) (dr : c ≤ t → HasDerivAt g m t) :
    HasDerivAt p m t := by
  rcases lt_trichotomy t c with lt|eq|gt
  · exact (dl lt.le).congr_of_eventuallyEq
      (Filter.eventually_of_mem (gt_mem_nhds lt) fun _ h => l _ (le_of_lt h))
  · subst t
    rw [← hasDerivWithinAt_univ,← Iic_union_Ici (a := c)]
    exact HasDerivWithinAt.union
      ((dl le_rfl).hasDerivWithinAt.congr (fun z hz => l z hz) (l _ le_rfl))
      ((dr le_rfl).hasDerivWithinAt.congr (fun z hz => r z hz) (r _ le_rfl))
  · exact (dr gt.le).congr_of_eventuallyEq
      (Filter.eventually_of_mem (lt_mem_nhds gt) fun _ h => r _ (le_of_lt h))

theorem k_right (h z : ℝ) (hz : h ≤ z) : k h z = shape z := by
  rcases hz.eq_or_lt with e|gt
  · subst z; simp [k,line]
  · exact if_neg gt.not_ge

theorem k_deriv (h z : ℝ) : HasDerivAt (k h) (slope h z) z := by
  refine glue (c := h) (f := line h) (fun _ le => if_pos le) (k_right h) ?_ ?_
  · intro le
    have p := (((hasDerivAt_id' z).sub_const h).const_mul (slopeAt h)).const_add (shape h)
    rw [slope, if_pos le]
    rw [mul_one] at p
    exact p
  · intro ge
    have eq : slope h z = slopeAt z := by
      rcases ge.eq_or_lt with e|gt
      · subst z;simp [slope]
      · exact if_neg gt.not_ge
    rw [eq];exact shape_deriv z

theorem area_deriv (h z : ℝ) : HasDerivAt (K h) (k h z) z := by
  refine glue (c := h) (f := lineArea h)
    (g := fun x => primitive x/2) (fun _ le => if_pos le) ?_ ?_ ?_
  · intro x hx
    rcases hx.eq_or_lt with e|gt
    · subst x; simp [K,lineArea]
    · exact if_neg gt.not_ge
  · intro le
    have p := (hasDerivAt_id' z).sub_const h
    have q := ((p.const_mul (shape h)).const_add (primitive h/2)).add
      (((p.pow 2).const_mul (slopeAt h)).div_const 2)
    rw [k,if_pos le]
    convert q using 1 <;> first | rfl | (unfold line;ring)
  · intro ge
    rw [k_right h z ge]
    convert (primitive_deriv z).div_const 2 using 1 <;> first | rfl | ring

theorem tangent (h s t : ℝ) (ht : 3 ≤ 2*t + 4*h) :
    k h s + slope h s*(t-s) ≤ shape t := by
  unfold k slope
  split_ifs with l
  · unfold line slopeAt shape
    linarith [mul_nonneg (sq_nonneg (t-h)) (sub_nonneg.mpr ht)]
  · have hp : 0 ≤ 2*t+4*s-3 := by linarith
    unfold slopeAt shape
    linarith [mul_nonneg (sq_nonneg (t-s)) hp]

theorem minor (z : ℝ) (hz : z ∈ UnitI) : k (3/4) z ≤ shape z := by
  simpa using tangent (3/4) z z (by linarith [hz.1])

theorem support : Support shape (k (3/4)) (slope (3/4)) (K (3/4)) :=
  ⟨minor,fun s _ t ht _ => tangent (3/4) s t (by linarith [ht.1]),
   fun t _ => k_deriv _ t,fun t _ => area_deriv _ t⟩

theorem reflected : Support (fun z => -shape z)
    (fun z => k (3/4) (1-z)) (fun z => -slope (3/4) (1-z))
    (fun z => -K (3/4) (1-z)) := by
  have rev (z : ℝ) : shape (1-z) = -shape z := by unfold shape;ring
  have mem (z : ℝ) (hz : z ∈ UnitI) : 1-z ∈ UnitI :=
    ⟨sub_nonneg.mpr hz.2,sub_le_self _ hz.1⟩
  refine ⟨?_,?_,?_,?_⟩
  · intro z hz; rw [← rev];exact minor _ (mem z hz)
  · intro s _ t ht _
    rw [← rev]
    linarith [tangent (3/4) (1-s) (1-t) (by linarith [ht.2])]
  · intro z _
    convert (k_deriv (3/4) (1-z)).comp z ((hasDerivAt_id' z).const_sub 1) using 1 <;>
      first | rfl | ring
  · intro z _
    convert ((area_deriv (3/4) (1-z)).comp z ((hasDerivAt_id' z).const_sub 1)).neg using 1 <;>
      first | rfl | ring

theorem score_bound {r : ℝ} (p : Complete shape r) : |r| ≤ D := by
  have l := complete_bound support p
  have u := complete_bound reflected (negate_score p)
  norm_num [K,lineArea,shape,slopeAt,primitive] at l u
  unfold D
  rw [abs_le]
  constructor <;> linarith

/-- First bring each job separately to h. Then finish together. -/
theorem serial_first {h : ℝ} (hh : h ∈ UnitI) : Complete shape (-gain h) := by
  have a := batch shape (a := 0) (by norm_num [UnitI]) hh hh.1
  have c := together (fun z _ => primitive_deriv z) hh (c := 1) (by norm_num [UnitI]) hh.2
  unfold Complete
  convert a.join c using 1
  unfold shape primitive gain
  ring

/-- First work together up to 1-h, then finish the jobs separately. -/
theorem joint_first {h : ℝ} (hh : h ∈ UnitI) : Complete shape (gain h) := by
  have ht : 1-h ∈ UnitI := ⟨sub_nonneg.mpr hh.2,sub_le_self _ hh.1⟩
  have a := together (fun z _ => primitive_deriv z) (a := 0) (by norm_num [UnitI]) ht ht.1
  have c := batch shape ht (c := 1) (by norm_num [UnitI]) ht.2
  unfold Complete
  convert a.join c using 1
  unfold shape primitive gain
  ring

theorem switch {d : ℝ} (hd : d ∈ Icc 0 D) : ∃ h ∈ Icc (0:ℝ) (3/4), gain h = d := by
  refine intermediate_value_Icc (by norm_num : (0:ℝ) ≤ 3/4)
    (show Continuous gain by unfold gain;fun_prop).continuousOn ?_
  norm_num [gain,D] at hd ⊢
  exact hd

/-- Equality of the attainable sets, without randomized plans. -/
theorem scores (r : ℝ) : Complete shape r ↔ |r| ≤ D := by
  refine ⟨score_bound,fun hr => ?_⟩
  obtain ⟨h,hh,e⟩ := switch (show |r| ∈ Icc 0 D from ⟨abs_nonneg _,hr⟩)
  have h1 : h ∈ UnitI := ⟨hh.1,by linarith [hh.2]⟩
  rcases le_total 0 r with pos|neg
  · rw [abs_of_nonneg pos] at e
    rw [← e];exact joint_first h1
  · rw [abs_of_nonpos neg] at e
    simpa [e] using serial_first h1

/-- The minimum applies directly to elapsed time under the original rate.
The lower bound does not assume the path has already been scored. -/
theorem minimum (s : ℝ) :
    IsLeast {t : ℝ | Complete (value s) t} (3 - D*|s|) := by
  rcases le_total 0 s with hs|hs
  · rw [abs_of_nonneg hs]
    constructor
    · have p := clock (serial_first (h := 3/4) (by norm_num [UnitI])) s
      change Complete (rate s shape) _
      convert p using 1
      unfold time gain D
      ring
    · intro t ht
      have l := lower_time support hs (show Complete (rate s shape) t from ht)
      norm_num [time,K,lineArea,shape,slopeAt,primitive] at l
      unfold D;linarith
  · rw [abs_of_nonpos hs]
    constructor
    · have p := clock (joint_first (h := 3/4) (by norm_num [UnitI])) s
      change Complete (rate s shape) _
      convert p using 1
      unfold time gain D
      ring
    · intro t ht
      have eq : value s = rate (-s) (fun z => -shape z) := by
        ext z;unfold value rate;ring
      change Complete (value s) t at ht
      rw [eq] at ht
      have l := lower_time reflected (neg_nonneg.mpr hs) ht
      norm_num [time,K,lineArea,shape,slopeAt,primitive] at l
      unfold D;linarith

end ResearchLab.WorkResponse
