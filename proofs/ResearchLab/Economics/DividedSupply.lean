import ResearchLab.Economics.RealTerms

/-! Each country controls only its own two endowments, with no foreign
claims. Compare national, coordinated changes to either quantity. Both
services trade at the competitive prices after the supply decisions. -/
namespace ResearchLab.DividedSupply
noncomputable section

def share (x y : ℝ) := x/(x+y)
def curve (u v r : ℝ) := u*(1-r)^2+v*r^2
/-- Total supplies x,y. The other producer puts u,v on the market. -/
def take (u v x y : ℝ) := 2*(y * share x y - curve u v (share x y))
def slope (u v z : ℝ) := 1+2*u-2*(u+v)*share z 1
def optimum (u v capacity z : ℝ) : Prop :=
  u ≤ z ∧ z ≤ capacity ∧ ∀ x y : ℝ, 0 < x → 0 < y → u ≤ x → v ≤ y →
    x ≤ capacity → y ≤ 1 → take u v x y ≤ take u v z 1

theorem receipts {x y : ℝ} (hx : 0 < x) (hy : 0 < y) (u v : ℝ) :
    take u v x y = y * RealTerms.realIncome (x/y) ((x-u)/x) ((y-v)/y) := by
  unfold take curve share RealTerms.realIncome
  field_simp
  ring

theorem difference (u v x y z : ℝ) :
    take u v x y - take u v z 1 =
      2*(slope u v z * (share x y-share z 1) -
        (u+v)*(share x y-share z 1)^2 - (1-y)*share x y) := by
  unfold take curve slope
  ring

/-- A supporting slope between the two capacity lines bounds every
combined deviation, including contracting both outputs at once. -/
theorem sufficient {u v cap z : ℝ} (hu : 0 ≤ u) (hv : 0 ≤ v)
    (hz : u ≤ z) (hp : 0 < z) (hc : z ≤ cap)
    (lo : 0 ≤ slope u v z) (hi : slope u v z ≤ 1+z)
    (slack : z = cap ∨ slope u v z = 0) :
    optimum u v cap z := by
  refine ⟨hz,hc,?_⟩
  intro x y hx hy _ _ roomy roomx
  have demand : 0 ≤ (1-y)*share x y :=
    mul_nonneg (sub_nonneg.mpr roomx) (by unfold share; positivity)
  have loss : 0 ≤ (u+v)*(share x y-share z 1)^2 := by positivity
  have bound : slope u v z * (share x y-share z 1) ≤ (1-y)*share x y := by
    rcases le_total (share x y) (share z 1) with le | ge
    · exact (mul_nonpos_of_nonneg_of_nonpos lo (sub_nonpos.mpr le)).trans demand
    rcases slack with rfl | h
    · refine (mul_le_mul_of_nonneg_right hi (sub_nonneg.mpr ge)).trans ?_
      have gap : (1-y)*share x y - (1+z)*(share x y-share z 1) = (z-x)*y/(x+y) := by
        unfold share
        field_simp
        ring
      rw [← sub_nonneg,gap]
      exact div_nonneg (mul_nonneg (sub_nonneg.mpr roomy) hy.le) (by positivity)
    · rw [h,zero_mul]; exact demand
  rw [← sub_nonpos, difference]
  linarith

theorem scaled {u v z : ℝ} (hz : 0 < z) :
    slope u v z * (1+z) = 1+2*u+(1-2*v)*z := by
  unfold slope share
  field_simp
  ring

theorem upper {u v z : ℝ} (hv : 0 ≤ v) (hz : u ≤ z) (hp : 1 ≤ z) :
    slope u v z ≤ 1+z := by
  have pos : 0 < z := by linarith
  rw [← mul_le_mul_iff_left₀ (show 0 < 1+z by positivity), scaled pos]
  nlinarith [mul_nonneg hv pos.le]

def level (u t k : ℝ) := min k ((1+2*u)/(1-2*t))

/-- k ≥ 1 is the potential scale of the faster sector. The other
country owns u there. The faster sector's home country owns t of the
unit endowment in the slower sector. This certifies one equilibrium. -/
theorem stable {k u t : ℝ} (hk : 1 ≤ k) (hu : 0 ≤ u) (hs : u ≤ k)
    (ht : 0 ≤ t) (half : t < 1/2) :
    1 ≤ level u t k ∧
    optimum u (1-t) k (level u t k) ∧
    optimum (level u t k-u) t (level u t k) (level u t k) := by
  have d : 0 < 1-2*t := by linarith
  have f : 1+2*u ≤ (1+2*u)/(1-2*t) := by
    rw [le_div_iff₀ d]
    nlinarith
  let z := level u t k
  have big : 1 ≤ z := le_min hk (by linarith)
  have pos : 0 < z := by linarith
  have h : u ≤ z := le_min hs (by linarith)
  have l : z ≤ k := min_le_left ..
  have w : z ≤ (1+2*u)/(1-2*t) := min_le_right ..
  have a := (le_div_iff₀ d).mp w
  have v : 0 ≤ 1-t := by linarith
  have one : 0 < 1+z := by positivity
  refine ⟨big, sufficient hu v h pos l ?_ (upper v h big) ?_,
    sufficient (sub_nonneg.mpr h) ht (by linarith : z-u ≤ z) pos le_rfl ?_
      (upper ht (by linarith) big) (Or.inl rfl)⟩
  · rw [← mul_le_mul_iff_left₀ one, zero_mul, scaled pos]
    linarith
  · rcases min_choice k ((1+2*u)/(1-2*t)) with e | e
    · exact Or.inl e
    right
    have eq : z * (1-2*t) = 1+2*u := (eq_div_iff d.ne').mp e
    rw [← mul_left_inj' one.ne', zero_mul, scaled pos]
    linarith
  · rw [← mul_le_mul_iff_left₀ one,zero_mul,scaled pos]
    nlinarith

theorem curtail {s t k : ℝ} (half : t < 1/2) :
    level ((1-s)*k) t k < k ↔ 1 < (2*(s-t)-1)*k := by
  have d : 0 < 1-2*t := by linarith
  unfold level
  rw [min_lt_iff,div_lt_iff₀ d]
  constructor
  · rintro (a|a) <;> linarith
  · intro h; right; linarith

end
end ResearchLab.DividedSupply
