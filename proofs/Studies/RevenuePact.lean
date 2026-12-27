import ResearchLab.Economics.NationalSupply
import Mathlib.Analysis.Real.Sqrt

/-! Sustain sales (4,1) by revenue sharing. After detected deviation,
permanent reversion to (1,1), home ownership. A country can withhold
quantity and refuse to remit income in the same period. -/
namespace Studies.RevenuePact
open ResearchLab.RealTerms ResearchLab.NationalSupply
noncomputable section

/-- One-period utilities, weighted by 1-d. Continuation is worth 1/2
after default. Under compliance the same on-path utilities recur. -/
def temptation (d u : ℝ) := (1-d)*u+d/2
def left (a b : ℝ) := (8-8*a+32*b)/25
def right (a b : ℝ) := (32-32*b+8*a)/25

def pact (d a b : ℝ) : Prop :=
  (∀ x : ℝ, 0 < x → x ≤ 4 → temptation d (income 1 b x 1) ≤ left a b) ∧
  (∀ y : ℝ, 0 < y → y ≤ 1 → temptation d (income 1 a y 4) ≤ right a b)

theorem values (a b : ℝ) :
    income (1-a) b 4 1 = left a b ∧ income (1-b) a 1 4 = right a b ∧
    left a b + right a b = 8/5 ∧ income 1 0 1 1 = 1/2 ∧
    equilibrium 1 0 4 1 1 := by
  rw [home (by norm_num) (by norm_num) (by norm_num)]
  norm_num [income, left, right]
  all_goals repeat' constructor
  all_goals ring

def rate := 3 * Real.sqrt 39 / (8*(Real.sqrt 39+5))
def patience := 64*rate/39
def trial := 1/(1-2*rate)

theorem interval : 1/5 < rate ∧ rate < 21/100 ∧ 0 < patience ∧ patience < 1 := by
  have h := Real.sq_sqrt (by norm_num : (0:ℝ) ≤ 39)
  have h₁ := Real.sqrt_nonneg (39:ℝ)
  have lo : 6 < Real.sqrt 39 := by nlinarith
  have hi : Real.sqrt 39 < 25/4 := by nlinarith
  have a : 1/5 < rate ∧ rate < 21/100 := by
    unfold rate
    constructor <;> field_simp <;> linarith
  unfold patience
  exact ⟨a.1,a.2,by linarith [a.1],by linarith [a.2]⟩

theorem interior : 0 < trial ∧ trial ≤ 4 := by
  have h : 0 < 1 - 2*rate := by linarith [interval.2.1]
  unfold trial
  exact ⟨by positivity, (div_le_iff₀ h).mpr (by linarith [interval.2.1])⟩

theorem binding :
    income 1 rate trial 1 = 1/(2*(1-rate)) ∧
    temptation patience (income 1 rate trial 1) = left 0 rate ∧
    temptation patience (income 1 0 1 4) = right 0 rate := by
  have eq : income 1 rate trial 1 = 1/(2*(1-rate)) := by
    rw [units interior.1 (by norm_num), div_one, one_mul]
    have h : 0 < 1 - 2*rate := by linarith [interval.2.1]
    have e := loss (show rate < 1 by linarith [interval.2.1]) interior.1
    have a : (1-2*rate)*trial = 1 := mul_div_cancel₀ _ h.ne'
    rw [a,sub_self,zero_pow (by decide : 2 ≠ 0),zero_div,one_pow] at e
    linarith
  have square : 39*(3-8*rate)^2 = 1600*rate^2 := by
    unfold rate
    field_simp
    nlinarith [Real.sq_sqrt (by norm_num : (0:ℝ) ≤ 39)]
  refine ⟨eq,?_,?_⟩
  · rw [eq]
    have h : 0 < 1-rate := by linarith [interval.2.1]
    unfold temptation left patience
    field_simp
    nlinarith
  · unfold temptation right patience income
    ring

theorem enough {d : ℝ} (hd : patience ≤ d) (hu : d < 1) : pact d 0 rate := by
  have h : 0 < 1 - 2*rate := by linarith [interval.2.1]
  have hr : 0 ≤ rate := by linarith [interval.1]
  constructor
  · intro x hx _
    have p : income 1 rate x 1 ≤ income 1 rate trial 1 := by
      rw [units hx (by norm_num), units interior.1 (by norm_num), one_mul, one_mul,
        div_one, div_one]
      exact peak hr (by linarith) hx
    have hi : 1/2 ≤ income 1 rate trial 1 := by
      rw [binding.1]
      have v : 0 < 1-rate := by linarith
      field_simp
      linarith
    rw [← binding.2.1]
    unfold temptation
    nlinarith only [mul_nonneg (sub_nonneg.mpr hd) (sub_nonneg.mpr hi),
      mul_nonneg (sub_nonneg.mpr hu.le) (sub_nonneg.mpr p)]
  · intro y hy hy'
    have p : income 1 0 y 4 ≤ income 1 0 1 4 := by
      have bestY : best 1 0 1 4 1 := by
        rw [choice (by norm_num) (by norm_num) (by norm_num) (by norm_num)]
        norm_num
      exact bestY.2.2 y hy hy'
    rw [← binding.2.2]
    unfold temptation
    have hi : 1/2 ≤ income 1 0 1 4 := by norm_num [income]
    nlinarith only [mul_nonneg (sub_nonneg.mpr hd) (sub_nonneg.mpr hi),
      mul_nonneg (sub_nonneg.mpr hu.le) (sub_nonneg.mpr p)]

theorem slope {x : ℝ} (hx : 0 < x) (hl : x ≤ 4) :
    0 ≤ income 0 1 x 1 ∧ income 0 1 x 1 ≤ 32/25 := by
  unfold income
  constructor
  · positivity
  · field_simp
    nlinarith [mul_nonneg (sub_nonneg.mpr hl) hx.le]

theorem necessary {a b d : ℝ} (ha : 0 ≤ a) (hd : 0 ≤ d)
    (hu : d < 1) (p : pact d a b) : patience ≤ d := by
  by_contra! fail
  have cut : b-a/4 < rate := by
    have t := p.2 1 (by norm_num) le_rfl
    have v := mul_nonneg (sub_nonneg.mpr hu.le) ha
    unfold patience at fail
    unfold temptation right income at t
    nlinarith
  have gap := sub_pos.mpr cut
  have level : 1/2 < income 1 rate trial 1 := by
    have h : 0 < 1-rate := by linarith [interval.2.1]
    rw [binding.1]
    field_simp
    linarith [interval.1]
  have rise : income 1 rate trial 1 - income 1 b trial 1 ≤ 32/25*(rate-(b-a/4)) := by
    have eq : income 1 rate trial 1 - income 1 b trial 1 =
        income 0 1 trial 1 * (rate-b) := by unfold income; ring
    rw [eq]
    have sl := slope interior.1 interior.2
    nlinarith only [mul_nonneg sl.1 ha, mul_nonneg (sub_nonneg.mpr sl.2) gap.le]
  have trialX := p.1 trial interior.1 interior.2
  have strict := mul_pos (sub_pos.mpr fail) (sub_pos.mpr level)
  have tie := binding.2.1
  unfold temptation left at trialX tie
  nlinarith only [strict,trialX,tie,mul_nonneg hd gap.le,
    mul_nonneg (sub_nonneg.mpr hu.le) (sub_nonneg.mpr rise)]

theorem minimum {d : ℝ} (hd : 0 ≤ d) (hu : d < 1) :
    (∃ a b, 0 ≤ a ∧ a ≤ 1 ∧ 0 ≤ b ∧ b ≤ 1 ∧ pact d a b) ↔ patience ≤ d := by
  constructor
  · rintro ⟨_,_,ha,_,_,_,p⟩
    exact necessary ha hd hu p
  · intro h
    exact ⟨0,rate,le_rfl,by norm_num,by linarith [interval.1],
      by linarith [interval.2.1],enough h hu⟩

/-- A conditional transfer arrives only for the full verified delivery.
The scarce supplier can refuse it. For a deviation in either quantity
the deviator's best current income excludes all inbound payments. -/
def checked (d b : ℝ) : Prop :=
  (∀ x : ℝ, 0 < x → x ≤ 4 → temptation d (income 1 0 x 1) ≤ left 0 b) ∧
  (∀ y : ℝ, 0 < y → y ≤ 1 → temptation d (income 1 0 y 4) ≤ right 0 b)

theorem conditional {d : ℝ} (hu : d < 1) :
    (∃ b, 0 ≤ b ∧ b ≤ 1 ∧ checked d b) ↔ 3/13 ≤ d := by
  constructor
  · rintro ⟨b,_,_,p⟩
    have x := p.1 1 (by norm_num) (by norm_num)
    have y := p.2 1 (by norm_num) (by norm_num)
    unfold temptation left income at x
    unfold temptation right income at y
    linarith
  · intro h
    refine ⟨9/64, by norm_num, by norm_num, ?_, ?_⟩
    · intro x hx lx
      have k := (values 0 0).2.2.2.2.1.2.2 x hx lx
      unfold temptation left
      have w := (values 0 0).2.2.2.1
      rw [w] at k
      nlinarith
    · intro y hy ly
      have k : best 1 0 1 4 1 := by
        rw [choice (by norm_num) (by norm_num) (by norm_num) (by norm_num)]
        norm_num
      have l := k.2.2 y hy ly
      rw [show income 1 0 1 4 = 32/25 by norm_num [income]] at l
      unfold temptation right
      nlinarith

theorem saving : (3:ℝ)/13 < 1/3 ∧ 1/3 < patience ∧ patience < 7/20 := by
  have low : 13/64 < rate := by
    have h := Real.sq_sqrt (by norm_num : (0:ℝ) ≤ 39)
    have lo : 6 < Real.sqrt 39 := by nlinarith [Real.sqrt_nonneg (39:ℝ)]
    unfold rate
    field_simp
    linarith
  unfold patience
  exact ⟨by norm_num,by linarith,by linarith [interval.2.1]⟩

end
end Studies.RevenuePact
