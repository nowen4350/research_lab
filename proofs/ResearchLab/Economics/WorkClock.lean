import ResearchLab.Economics.CoupledWork

/-! Change the response law without changing a progress path. -/
noncomputable section
namespace ResearchLab.CoupledWork

/-- Time per unit of work when the other site has completed fraction z. -/
def rate (s : ℝ) (b : ℝ → ℝ) (z : ℝ) := 2-z + s*b z
def base (a c : ℝ) := 2*(a+c) - a*c
def time (s r : ℝ) := 3 + s*r

variable {b x y w dx dy k dK K : ℝ → ℝ} {a c f g r : ℝ}

theorem Leg.reprice (h : Leg b x y w dx dy) (s : ℝ) :
    Leg (rate s b) x y (fun t => base (x t) (y t) + s*w t) dx dy := by
  refine ⟨h.state,h.forward,h.left,h.right,?_⟩
  intro t ht
  have hx := h.left t ht
  have hy := h.right t ht
  have h' := (((hx.add hy).const_mul 2).sub (hx.mul hy)).add ((h.charge t ht).const_mul s)
  convert h' using 1 <;> first | rfl | (unfold rate; ring)

/-- Summing the actual crew requirement along the same path amounts to
repricing its signed response, including for simultaneous work. -/
theorem Route.reprice (p : Route b a c f g r) (s : ℝ) :
    Route (rate s b) a c f g (base f g - base a c + s*r) := by
  induction p with
  | leg h =>
    have q := Route.leg (h.reprice s)
    convert q using 1
    ring
  | join _ _ ih1 ih2 =>
    convert ih1.join ih2 using 1
    ring

theorem clock (p : Complete b r) (s : ℝ) : Complete (rate s b) (time s r) := by
  have q := Route.reprice p s
  convert q using 1
  unfold time base
  ring

/-- At unit clock speed, a positive time requirement gives a pair of
coupled ODEs with a nonnegative allocation that sums to one. -/
theorem crew (h : Leg b x y w dx dy) (pos : ∀ z ∈ UnitI, 0 < b z)
    {t : ℝ} (ht : t ∈ UnitI) (unit : HasDerivAt w 1 t) :
    ∃ u ∈ UnitI, HasDerivAt x (u / b (y t)) t ∧ HasDerivAt y ((1-u) / b (x t)) t := by
  have eq := unit.unique (h.charge t ht)
  have px := pos _ (h.state t ht).1
  have py := pos _ (h.state t ht).2
  have ha := h.forward t ht
  refine ⟨b (y t)*dx t,⟨mul_nonneg py.le ha.1,?_⟩,?_,?_⟩
  · linarith [mul_nonneg px.le ha.2]
  · rw [mul_div_cancel_left₀ _ py.ne']; exact h.left t ht
  · rw [show 1 - b (y t)*dx t = b (x t)*dy t by linarith,mul_div_cancel_left₀ _ px.ne']
    exact h.right t ht

/-- Conversely, a schedule in elapsed time gives a leg in the work clock. -/
theorem elapsed {u : ℝ → ℝ} {D : ℝ} (duration : 0 ≤ D) (pos : ∀ z ∈ UnitI, 0 < b z)
    (state : ∀ t ∈ UnitI, x t ∈ UnitI ∧ y t ∈ UnitI)
    (control : ∀ t ∈ UnitI, u t ∈ UnitI)
    (hx : ∀ t ∈ UnitI, HasDerivAt x (D*u t / b (y t)) t)
    (hy : ∀ t ∈ UnitI, HasDerivAt y (D*(1-u t) / b (x t)) t) :
    Leg b x y (fun t => D*t) (fun t => D*u t / b (y t)) (fun t => D*(1-u t) / b (x t)) := by
  refine ⟨state,?_,hx,hy,?_⟩
  · intro t ht
    exact ⟨div_nonneg (mul_nonneg duration (control t ht).1) (pos _ (state t ht).2).le,
      div_nonneg (mul_nonneg duration (sub_nonneg.mpr (control t ht).2)) (pos _ (state t ht).1).le⟩
  · intro t ht
    rw [mul_div_cancel₀ _ (pos _ (state t ht).2).ne', mul_div_cancel₀ _ (pos _ (state t ht).1).ne']
    convert (hasDerivAt_id' t).const_mul D using 1 <;> first | rfl | ring

theorem Support.reprice (h : Support b k dK K) {s : ℝ} (hs : 0 ≤ s) :
    Support (rate s b) (rate s k) (fun z => -1+s*dK z)
      (fun z => 2*z-z^2/2+s*K z) := by
  refine ⟨?_,?_,?_,?_⟩
  · intro z hz
    exact add_le_add le_rfl (mul_le_mul_of_nonneg_left (h.minor z hz) hs)
  · intro z hz t ht le
    unfold rate
    linarith [mul_le_mul_of_nonneg_left (h.tangent z hz t ht le) hs]
  · intro z hz
    convert ((hasDerivAt_id' z).const_sub 2).add ((h.slope z hz).const_mul s) using 1 <;> rfl
  · intro z hz
    have d := hasDerivAt_id' z
    convert ((d.const_mul 2).sub ((d.pow 2).div_const 2)).add
      ((h.area z hz).const_mul s) using 1 <;> first | rfl | simp [rate]

theorem lower_time (h : Support b k dK K) {s : ℝ} (hs : 0 ≤ s)
    (p : Complete (rate s b) r) : time s (2*(K 1-K 0)) ≤ r := by
  have l := complete_bound (h.reprice hs) p
  unfold time
  linarith

theorem negate_score (p : Route b a c f g r) :
    Route (fun z => -b z) a c f g (-r) := by
  induction p with
  | @leg x y w dx dy h =>
    have l : Leg (fun z => -b z) x y (fun t => -w t) dx dy := by
      refine ⟨h.state,h.forward,h.left,h.right,?_⟩
      intro t ht
      convert (h.charge t ht).neg using 1 <;> first | rfl | ring
    convert Route.leg l using 1
    ring
  | join _ _ ih1 ih2 => rw [neg_add]; exact ih1.join ih2

theorem flip (p : Route b a c f g r) : Route b c a g f r := by
  induction p with
  | @leg x y w dx dy h =>
    have l : Leg b y x w dy dx := by
      refine ⟨fun t ht => (h.state t ht).symm,fun t ht => (h.forward t ht).symm,
        h.right,h.left,?_⟩
      intro t ht
      rw [add_comm]
      exact h.charge t ht
    exact Route.leg l
  | join _ _ ih1 ih2 => exact ih1.join ih2

def advance (a c t : ℝ) := a + (c-a)*t

theorem segment {z : ℝ} (ha : a ∈ UnitI) (hc : c ∈ UnitI)
    (le : a ≤ c) (hz : z ∈ UnitI) : advance a c z ∈ UnitI := by
  unfold advance
  constructor <;> nlinarith [ha.1,hc.2,hz.1,hz.2]

theorem step_deriv (a c t : ℝ) : HasDerivAt (advance a c) (c-a) t := by
  have p := ((hasDerivAt_id' t).const_mul (c-a)).const_add a
  rw [mul_one] at p
  exact p

theorem axis (b : ℝ → ℝ) (ha : a ∈ UnitI) (hc : c ∈ UnitI)
    (le : a ≤ c) (hf : f ∈ UnitI) : Route b a f c f ((c-a)*b f) := by
  have p : Leg b (advance a c) (fun _ => f) (fun t => b f * advance a c t)
      (fun _ => c-a) (fun _ => 0) := by
    refine ⟨fun _ ht => ⟨segment ha hc le ht,hf⟩,fun _ _ => ⟨sub_nonneg.mpr le,le_rfl⟩,
      fun t _ => step_deriv a c t,fun t _ => hasDerivAt_const t f,?_⟩
    intro t _
    simpa using (step_deriv a c t).const_mul (b f)
  have q := Route.leg p
  rw [show advance a c 0 = a by simp [advance],show advance a c 1 = c by simp [advance]] at q
  convert q using 1
  ring

theorem batch (b : ℝ → ℝ) (ha : a ∈ UnitI) (hc : c ∈ UnitI)
    (le : a ≤ c) : Route b a a c c ((c-a)*(b a + b c)) := by
  rw [mul_add]
  exact (axis b ha hc le ha).join (flip (axis b ha hc le hc))

theorem together {F : ℝ → ℝ} (hF : ∀ t ∈ UnitI, HasDerivAt F (2*b t) t)
    (ha : a ∈ UnitI) (hc : c ∈ UnitI) (le : a ≤ c) :
    Route b a a c c (F c-F a) := by
  have p : Leg b (advance a c) (advance a c) (fun t => F (advance a c t))
      (fun _ => c-a) (fun _ => c-a) := by
    refine ⟨fun _ ht => ⟨segment ha hc le ht,segment ha hc le ht⟩,
      fun _ _ => ⟨sub_nonneg.mpr le,sub_nonneg.mpr le⟩,
      fun t _ => step_deriv a c t,fun t _ => step_deriv a c t,?_⟩
    intro t ht
    convert (hF _ (segment ha hc le ht)).comp t (step_deriv a c t) using 1 <;>
      first | rfl | ring
  have q := Route.leg p
  rw [show advance a c 0 = a by simp [advance],show advance a c 1 = c by simp [advance]] at q
  exact q

end ResearchLab.CoupledWork
