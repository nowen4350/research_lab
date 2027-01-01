import ResearchLab.Economics.Stock

/-!
Two jobs use one crew. The amount charged for progress on one job depends
on progress on the other. Paths are parametrized by any nondecreasing
work clock. Signed charges let us separate known and uncertain costs.
-/
noncomputable section
namespace ResearchLab.CoupledWork
open Set

abbrev UnitI := Icc (0:ℝ) 1

/-- One smooth piece. The derivatives need only be nonnegative on the piece. -/
structure Leg (b x y w dx dy : ℝ → ℝ) : Prop where
  state : ∀ t ∈ UnitI, x t ∈ UnitI ∧ y t ∈ UnitI
  forward : ∀ t ∈ UnitI, 0 ≤ dx t ∧ 0 ≤ dy t
  left : ∀ t ∈ UnitI, HasDerivAt x (dx t) t
  right : ∀ t ∈ UnitI, HasDerivAt y (dy t) t
  charge : ∀ t ∈ UnitI, HasDerivAt w (b (y t) * dx t + b (x t) * dy t) t

/-- Existence of a path with a given signed line integral. No bound on the
finite number of switches, no fixed grid, and both jobs may advance at once. -/
inductive Route (b : ℝ → ℝ) : ℝ → ℝ → ℝ → ℝ → ℝ → Prop where
  | leg {x y w dx dy : ℝ → ℝ} (h : Leg b x y w dx dy) :
      Route b (x 0) (y 0) (x 1) (y 1) (w 1 - w 0)
  | join {a c d e f g s r : ℝ} (h : Route b a c d e s) (k : Route b d e f g r) :
      Route b a c f g (s+r)

abbrev Complete (b : ℝ → ℝ) (score : ℝ) := Route b 0 0 1 1 score

variable {b x y w dx dy : ℝ → ℝ}

/-- A dual certificate. k is a differentiable convex lower bound on b.
The supporting lines are only needed to the right of their base point. -/
structure Support (b k dK K : ℝ → ℝ) : Prop where
  minor : ∀ s ∈ UnitI, k s ≤ b s
  tangent : ∀ s ∈ UnitI, ∀ t ∈ UnitI, s ≤ t → k s + dK s * (t-s) ≤ b t
  slope : ∀ s ∈ UnitI, HasDerivAt k (dK s) s
  area : ∀ s ∈ UnitI, HasDerivAt K (k s) s

variable {k dK K : ℝ → ℝ}

def side (k K : ℝ → ℝ) (s t : ℝ) := 2*K s + (t-s)*k s

def potential (k K : ℝ → ℝ) (s t : ℝ) :=
  if s ≤ t then side k K s t else side k K t s

def chargeRate (k dK : ℝ → ℝ) (s t a c : ℝ) :=
  (k s + dK s * (t-s))*a + k s*c

theorem side_deriv (h : Support b k dK K) {t a c : ℝ} (hx : HasDerivAt x a t)
    (hy : HasDerivAt y c t) (hs : x t ∈ UnitI) :
    HasDerivAt (fun u => side k K (x u) (y u)) (chargeRate k dK (x t) (y t) a c) t := by
  have hK := (h.area _ hs).comp t hx
  have hk := (h.slope _ hs).comp t hx
  convert (hK.const_mul 2).add ((hy.sub hx).mul hk) using 1 <;>
    first | rfl | (simp only [chargeRate,Function.comp_apply,Pi.sub_apply]; ring)

theorem rate_le (h : Support b k dK K) {s t a c : ℝ} (hs : s ∈ UnitI)
    (ht : t ∈ UnitI) (st : s ≤ t) (ha : 0 ≤ a) (hc : 0 ≤ c) :
    chargeRate k dK s t a c ≤ b t*a + b s*c :=
  add_le_add (mul_le_mul_of_nonneg_right (h.tangent s hs t ht st) ha)
    (mul_le_mul_of_nonneg_right (h.minor s hs) hc)

theorem potential_deriv (h : Support b k dK K) {t a c : ℝ} (hx : HasDerivAt x a t)
    (hy : HasDerivAt y c t) (hs : x t ∈ UnitI) (hr : y t ∈ UnitI)
    (ha : 0 ≤ a) (hc : 0 ≤ c) :
    ∃ v, HasDerivAt (fun u => potential k K (x u) (y u)) v t ∧ v ≤ b (y t)*a + b (x t)*c := by
  have dl := side_deriv h hx hy hs
  have dr := side_deriv h hy hx hr
  rcases lt_trichotomy (x t) (y t) with lt|eq|gt
  · refine ⟨_,dl.congr_of_eventuallyEq ?_,rate_le h hs hr lt.le ha hc⟩
    exact (hx.continuousAt.eventually_lt hy.continuousAt lt).mono
      fun s hlt => if_pos hlt.le
  · have same : chargeRate k dK (y t) (x t) c a = chargeRate k dK (x t) (y t) a c := by
      rw [eq]; unfold chargeRate; ring
    rw [same] at dr
    refine ⟨_,?_,rate_le h hs hr eq.le ha hc⟩
    let l := {u | x u ≤ y u}
    let r := {u | y u ≤ x u}
    have union : l ∪ r = univ := eq_univ_of_forall (fun u => le_total (x u) (y u))
    rw [← hasDerivWithinAt_univ,← union]
    refine HasDerivWithinAt.union
      (dl.hasDerivWithinAt.congr_of_mem (fun u hu => if_pos hu) eq.le)
      (dr.hasDerivWithinAt.congr_of_mem ?_ eq.ge)
    intro u hu
    change y u ≤ x u at hu
    rcases hu.eq_or_lt with e|e
    · simp [potential,e]
    · exact if_neg e.not_ge
  · refine ⟨_,dr.congr_of_eventuallyEq ?_,?_⟩
    · exact (hy.continuousAt.eventually_lt hx.continuousAt gt).mono
        fun s hgt => if_neg hgt.not_ge
    · rw [add_comm]; exact rate_le h hr hs gt.le hc ha

theorem leg_bound (h : Support b k dK K) (p : Leg b x y w dx dy) :
    potential k K (x 1) (y 1) - potential k K (x 0) (y 0) ≤ w 1 - w 0 := by
  let f := fun t => potential k K (x t) (y t)
  have diff (t : ℝ) (ht : t ∈ UnitI) :
      ∃ v, HasDerivAt f v t ∧ v ≤ b (y t)*dx t + b (x t)*dy t :=
    potential_deriv h (p.left t ht) (p.right t ht) (p.state t ht).1
      (p.state t ht).2 (p.forward t ht).1 (p.forward t ht).2
  have slope (t : ℝ) (ht : t ∈ UnitI) :
      HasDerivAt f (deriv f t) t ∧ deriv f t ≤ b (y t)*dx t + b (x t)*dy t := by
    obtain ⟨v,hv,le⟩ := diff t ht
    rw [hv.deriv]; exact ⟨hv,le⟩
  have bd : f 1 ≤ w 1 + (f 0 - w 0) := by
    refine Stock.compare_paths (df := deriv f) (dg := fun t => b (y t)*dx t + b (x t)*dy t)
      (g := fun t => w t + (f 0 - w 0)) (fun t ht => (slope t ht).1)
      (fun t ht => (p.charge t ht).add_const _) (by linarith) (fun t ht _ => (slope t ht).2)
      1 (by norm_num [UnitI])
  change f 1 - f 0 ≤ w 1 - w 0
  linarith

/-- All feasible paths obey the same lower bound, even with arbitrarily
many crossings of the diagonal inside a leg. -/
theorem route_bound (h : Support b k dK K) {a c e g s : ℝ} (p : Route b a c e g s) :
    potential k K e g - potential k K a c ≤ s := by
  induction p with
  | leg hp => exact leg_bound h hp
  | join _ _ ih1 ih2 => linarith

theorem complete_bound (h : Support b k dK K) {s : ℝ} (p : Complete b s) :
    2*(K 1 - K 0) ≤ s := by
  have l := route_bound h p
  simp only [potential,le_refl,if_true,side,sub_self,zero_mul,add_zero] at l
  linarith

end ResearchLab.CoupledWork
