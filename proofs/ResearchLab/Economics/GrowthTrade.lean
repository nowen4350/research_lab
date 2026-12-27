import ResearchLab.Economics.Reproduction
import Mathlib.Analysis.Real.Sqrt
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.NormNum

/-! A two-location example. Each production attempt ties up one unit of
machinery M and one unit of execution H in the same place for one period.
F can build six M or 3/2 H per attempt, U two M or three H. Fractions and
disposal allowed. Forward deliveries retain u and v. The counterflows
are allowed even at no cost. No preferences, transfers or country labels. -/

namespace ResearchLab.GrowthTrade

structure Stock where
  fm : ℝ
  fh : ℝ
  um : ℝ
  uh : ℝ

structure Plan where
  f : ℝ
  z : ℝ
  x : ℝ
  y : ℝ
  m : ℝ
  h : ℝ
  backM : ℝ
  backH : ℝ

def Plan.allowed (b : Plan) (k : Stock) : Prop :=
  0 ≤ b.x ∧ b.x ≤ b.f ∧ b.f ≤ k.fm ∧ b.f ≤ k.fh ∧
  0 ≤ b.y ∧ b.y ≤ b.z ∧ b.z ≤ k.um ∧ b.z ≤ k.uh ∧
  0 ≤ b.m ∧ 0 ≤ b.h ∧ 0 ≤ b.backM ∧ 0 ≤ b.backH

/-- x attempts build machinery in F. y attempts build execution hardware in U.
Shipping is permitted only from gross production. -/
def Plan.ship (b : Plan) : Prop :=
  b.m ≤ 6*b.x ∧ b.h ≤ 3*b.y ∧ b.backM ≤ 2*(b.z-b.y) ∧ b.backH ≤ 3/2*(b.f-b.x)

def step (u v s : ℝ) (k next : Stock) (b : Plan) : Prop :=
  b.allowed k ∧ b.ship ∧
  next.fm ≤ s*k.fm + 6*b.x - b.m + b.backM ∧
  next.fh ≤ s*k.fh + 3/2*(b.f-b.x) - b.backH + v*b.h ∧
  next.um ≤ s*k.um + 2*(b.z-b.y) - b.backM + u*b.m ∧
  next.uh ≤ s*k.uh + 3*b.y - b.h + b.backH

/-- p(M,F)+p(H,F)=1, p(M,U)+p(H,U)=r. These are accounting weights. -/
noncomputable def val (g r : ℝ) (k : Stock) : ℝ :=
  (g/6)*k.fm + (1-g/6)*k.fh + (r*(1-g/3))*k.um + (r*g/3)*k.uh

def weights (u v g r : ℝ) : Prop :=
  0 < r ∧ u*(r*(1-g/3)) ≤ g/6 ∧ v*(1-g/6) ≤ r*g/3 ∧
  g/6 ≤ r*(1-g/3) ∧ r*g/3 ≤ 1-g/6

theorem bound {u v g r s : ℝ} {k next : Stock} {b : Plan}
    (lo : 6/5 ≤ g) (hi : g ≤ 2) (ok : weights u v g r) (feasible : step u v s k next b) :
    val g r next ≤ (s+g)*val g r k := by
  obtain ⟨hr,hm,hh,hbm,hbh⟩ := ok
  obtain ⟨⟨_,hxf,hfm,hfh,_,hyz,hum,huh,hm0,hh0,hbm0,hbh0⟩,_,m1,h1,m2,h2⟩ := feasible
  have gp : 0 ≤ g := by linarith
  have a : 0 ≤ g/6 := by linarith
  have c : 0 ≤ 1-g/6 := by linarith
  have d : 0 ≤ r*(1-g/3) := a.trans hbm
  have e : 0 ≤ r*g/3 := by positivity
  have qf : b.f ≤ (g/6)*k.fm + (1-g/6)*k.fh := by
    linarith only [mul_le_mul_of_nonneg_left hfm a,mul_le_mul_of_nonneg_left hfh c]
  have qu : r*b.z ≤ (r*(1-g/3))*k.um + (r*g/3)*k.uh := by
    linarith only [mul_le_mul_of_nonneg_left hum d,mul_le_mul_of_nonneg_left huh e]
  have localF : (1-g/6)*(3/2*(b.f-b.x)) ≤ g*(b.f-b.x) := by
    have : (1-g/6)*(3/2) ≤ g := by linarith
    rw [← mul_assoc]
    exact mul_le_mul_of_nonneg_right this (sub_nonneg.mpr hxf)
  have localU : (r*(1-g/3))*(2*(b.z-b.y)) ≤ r*g*(b.z-b.y) := by
    have : (1-g/3)*2 ≤ g := by linarith
    rw [← mul_assoc,mul_assoc r]
    exact mul_le_mul_of_nonneg_right (mul_le_mul_of_nonneg_left this hr.le) (sub_nonneg.mpr hyz)
  unfold val
  linarith only [mul_le_mul_of_nonneg_left m1 a,mul_le_mul_of_nonneg_left h1 c,
    mul_le_mul_of_nonneg_left m2 d,mul_le_mul_of_nonneg_left h2 e,
    localF,localU,mul_le_mul_of_nonneg_left qf gp,mul_le_mul_of_nonneg_left qu gp,
    mul_le_mul_of_nonneg_right hm hm0,mul_le_mul_of_nonneg_right hh hh0,
    mul_le_mul_of_nonneg_right hbm hbm0,mul_le_mul_of_nonneg_right hbh hbh0]

theorem possible_weights {u v g : ℝ} (hu1 : u ≤ 1)
    (hv1 : v ≤ 1) (lo : 6/5 ≤ g) (hi : g ≤ 2)
    (cut : u*v*(6-g)*(3-g) ≤ g^2) :
    ∃ r, weights u v g r := by
  have gp : 0 < g := by linarith
  have b : 0 < 3-g := by linarith
  have a : 0 < 6-g := by linarith
  let r := max (g/(2*(3-g))) (v*(6-g)/(2*g))
  have hr : 0 < r := lt_of_lt_of_le (by positivity : 0 < g/(2*(3-g))) (le_max_left _ _)
  have lm := (div_le_iff₀ (by positivity : 0 < 2*(3-g))).mp
    (le_max_left (g/(2*(3-g))) (v*(6-g)/(2*g)))
  have lh := (div_le_iff₀ (by positivity : 0 < 2*g)).mp
    (le_max_right (g/(2*(3-g))) (v*(6-g)/(2*g)))
  have rb : r ≤ (6-g)/(2*g) := by
    apply max_le
    · rw [div_le_div_iff₀ (by positivity) (by positivity)]
      linarith
    · have x : v*(6-g) ≤ 6-g := by simpa using mul_le_mul_of_nonneg_right hv1 a.le
      exact div_le_div_of_nonneg_right x (by positivity)
  refine ⟨r,hr,?_,?_,?_,?_⟩
  · dsimp [r]
    rcases le_total (g/(2*(3-g))) (v*(6-g)/(2*g)) with h|h
    · rw [max_eq_right h]
      field_simp
      linarith only [cut]
    · rw [max_eq_left h]
      field_simp
      linarith only [hu1]
  · dsimp [r]
    linarith only [lh]
  · dsimp [r]
    linarith only [lm]
  · linarith only [(le_div_iff₀ (by positivity : 0 < 2*g)).mp rb]

noncomputable def frontier (q : ℝ) : ℝ :=
  if 6*q ≤ 1 then 6/5 else 12*q/(3*q + Real.sqrt (q^2+8*q))

theorem formula {q : ℝ} (hq : 0 ≤ q) (unit : q ≤ 1) :
    6/5 ≤ frontier q ∧ frontier q ≤ 2 ∧
    q*(6-frontier q)*(3-frontier q) ≤ (frontier q)^2 ∧
    (frontier q = 6/5 ∨ q*(6-frontier q)*(3-frontier q) = (frontier q)^2) := by
  unfold frontier
  split
  · rename_i h
    refine ⟨le_rfl, by norm_num, ?_, Or.inl rfl⟩
    linarith only [h]
  · rename_i h
    have pos : 0 < q := by linarith
    let d := Real.sqrt (q^2+8*q)
    have hd : 0 ≤ d := Real.sqrt_nonneg _
    have eq : d^2 = q^2 + 8*q := Real.sq_sqrt (by positivity)
    have dl : 3*q ≤ d := by
      nlinarith [mul_le_mul_of_nonneg_left unit hq]
    have du : d ≤ 7*q := by
      nlinarith [mul_le_mul_of_nonneg_left (le_of_not_ge h) hq]
    have den : 0 < 3*q + d := by linarith
    have exactRoot : q*(6-12*q/(3*q+d))*(3-12*q/(3*q+d)) = (12*q/(3*q+d))^2 := by
      field_simp
      linear_combination 18 * eq
    refine ⟨?_,?_,exactRoot.le,Or.inr exactRoot⟩
    · rw [le_div_iff₀ den]
      linarith only [du]
    · rw [div_le_iff₀ den]
      linarith only [dl]

noncomputable def scale (g : ℝ) (k : Stock) : Stock :=
  ⟨g*k.fm,g*k.fh,g*k.um,g*k.uh⟩

theorem scale_value (g r w : ℝ) (k : Stock) :
    val g r (scale w k) = w * val g r k := by
  simp only [scale,val]
  ring

/-- Both places can gain 6/5 of their current scale per period without trade. -/
theorem local_path (u v s f z : ℝ) (hf : 0 ≤ f) (hz : 0 ≤ z) :
    step u v s ⟨f,f,z,z⟩ (scale (s+6/5) ⟨f,f,z,z⟩) ⟨f,z,f/5,2*z/5,0,0,0,0⟩ := by
  simp only [step,Plan.allowed,Plan.ship,scale]
  repeat' apply And.intro
  all_goals linarith

/-- A specialized witness operating at every scale w. -/
theorem specialized {u v g s w : ℝ} (hu : 0 < u) (lo : 6/5 ≤ g) (hi : g ≤ 2)
    (hw : 0 ≤ w) (clears : g^2 = u*v*(6-g)*(3-g)) :
    let f := g*w
    let z := u*(6-g)*w
    step u v s ⟨f,f,z,z⟩ (scale (s+g) ⟨f,f,z,z⟩)
      ⟨f,z,f,z,(6-g)*f,(3-g)*z,0,0⟩ := by
  have hp : 0 < g := by linarith
  have h6 : 0 < 6-g := by linarith
  have h3 : 0 < 3-g := by linarith
  have hf : 0 ≤ g*w := by positivity
  have hz : 0 ≤ u*(6-g)*w := by positivity
  dsimp only [step,Plan.allowed,Plan.ship,scale]
  refine ⟨⟨hf,le_rfl,le_rfl,le_rfl,hz,le_rfl,le_rfl,le_rfl,by positivity,
    by positivity,le_rfl,le_rfl⟩,?_,?_,?_,?_,?_⟩
  · refine ⟨?_,?_,?_,?_⟩
    · linarith only [mul_nonneg hp.le hf]
    · linarith only [mul_nonneg hp.le hz]
    · simp
    · simp
  · exact le_of_eq (by ring)
  · apply le_of_eq
    linear_combination w * clears
  · exact le_of_eq (by ring)
  · exact le_of_eq (by ring)

/-- For either regime, a positive mixture with an arbitrary common scale
achieves the best universal upper bound on the value of reproducible stock. -/
theorem optimal {u v : ℝ} (hu : 0 ≤ u) (hu1 : u ≤ 1) (hv : 0 ≤ v) (hv1 : v ≤ 1)
    (s : ℝ) :
    let g := frontier (u*v)
    ∃ r f z : ℝ, 0 < r ∧ 0 < f ∧ 0 < z ∧
      (∀ k next b, step u v s k next b → val g r next ≤ (s+g) * val g r k) ∧
      ∀ w : ℝ, 0 ≤ w → ∃ b, step u v s (scale w ⟨f,f,z,z⟩)
        (scale (s+g) (scale w ⟨f,f,z,z⟩)) b := by
  dsimp only
  have q := mul_le_one₀ hu1 hv hv1
  obtain ⟨lo,hi,cut,cases⟩ := formula (mul_nonneg hu hv) q
  obtain ⟨r,hr⟩ := possible_weights hu1 hv1 lo hi cut
  generalize frontier (u*v) = g at *
  rcases cases with h|h
  · subst g
    refine ⟨r,1,1,hr.1,by norm_num,by norm_num,fun _ _ _ => bound lo hi hr,?_⟩
    intro w hw
    simp only [scale,mul_one]
    exact ⟨_,local_path u v s w w hw hw⟩
  · have hp : 0 < g := by linarith
    have h6 : 0 < 6-g := by linarith
    have up : 0 < u := by
      by_contra! h0
      have zero := le_antisymm h0 hu
      rw [zero,zero_mul,zero_mul,zero_mul] at h
      nlinarith
    refine ⟨r,g,u*(6-g),hr.1,hp,by positivity,fun _ _ _ => bound lo hi hr,?_⟩
    intro w hw
    have m : scale w ⟨g,g,u*(6-g),u*(6-g)⟩ =
        ⟨g*w,g*w,u*(6-g)*w,u*(6-g)*w⟩ := by
      simp only [scale,mul_comm w]
    rw [m]
    exact ⟨_,specialized up lo hi hw h.symm⟩

/-- At the interior growth frontier both directions have equal marginal value
before and after delivery. Swapping the direction of losses can change quantities
without moving the relative value of the two specialized stocks. -/
theorem composition {u g r f z : ℝ} (balance : g*z = u*(6-g)*f)
    (price : 2*u*r*(3-g) = g) (hp : 0 < g) :
    2*(3-g)*(r*z) = (6-g)*f := by
  apply mul_left_cancel₀ hp.ne'
  linear_combination 2 * r * (3-g) * balance + (6-g)*f * price

theorem trade_gain {q : ℝ} (hq : 0 ≤ q) (h : q ≤ 1) :
    6/5 < frontier q ↔ 1 < 6*q := by
  obtain ⟨lo,_,cut,_⟩ := formula hq h
  constructor
  · intro high
    by_contra! none
    simp [frontier,none] at high
  · intro high
    by_contra! low
    rw [le_antisymm low lo] at cut
    linarith

/-- Each date may choose a new plan and use a different mix of goods. -/
theorem horizon {u v g r s : ℝ} (lo : 6/5 ≤ g) (hi : g ≤ 2) (ok : weights u v g r)
    (survive : 0 ≤ s) (k : ℕ → Stock) (feasible : ∀ t, ∃ b, step u v s (k t) (k (t+1)) b)
    (n : ℕ) : val g r (k n) ≤ (s+g)^n * val g r (k 0) := by
  induction n with
  | zero => simp
  | succ n ih =>
    obtain ⟨b,hb⟩ := feasible n
    rw [pow_succ',mul_assoc]
    exact (bound lo hi ok hb).trans (mul_le_mul_of_nonneg_left ih (by linarith))

theorem binding {u v g r : ℝ} (hp : 0 < g) (lt : g ≤ 2) (hu : 0 < u) (hr : weights u v g r)
    (clears : g^2 = u*v*(6-g)*(3-g)) :
    2*u*r*(3-g) = g ∧ v*(6-g) = 2*r*g := by
  obtain ⟨hr,hm,hh,_,_⟩ := hr
  have h1 : 2*u*r*(3-g) ≤ g := by linarith only [hm]
  have h2 : v*(6-g) ≤ 2*r*g := by linarith only [hh]
  have hup := mul_pos hu (by linarith : 0 < 3-g)
  constructor
  · apply le_antisymm h1
    apply le_of_mul_le_mul_right _ hp
    linarith only [mul_le_mul_of_nonneg_left h2 hup.le,clears]
  · apply le_antisymm h2
    apply le_of_mul_le_mul_left _ hup
    linarith only [mul_le_mul_of_nonneg_right h1 hp.le,clears]

end ResearchLab.GrowthTrade
