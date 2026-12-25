import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Normalize one budget and one baseline accepted unit to one.
    s is the fraction of time spent on the task and r the fraction remaining.
    h is added effort per attempt, q is relative yield. Other parallel resources
    jointly admit at most c accepted units. A serial saving and spare parallel
    capacity are different measurements. -/

namespace ResearchLab.CapitalService

noncomputable section

def effort (s r h : ℝ) : ℝ := 1 - s + s*r + h

def Can (e q c x : ℝ) : Prop := 0 ≤ x ∧ x ≤ c ∧ x*e ≤ q

def service (e q c : ℝ) : ℝ := min c (q/e)

variable {s r h e q c x : ℝ}

theorem frontier (he : 0 < e) (hx : 0 ≤ x) :
    Can e q c x ↔ x ≤ service e q c := by
  simp only [Can, hx, true_and, service, le_min_iff, le_div_iff₀ he]

theorem feasible (he : 0 < e) (hq : 0 ≤ q) (hc : 0 ≤ c) :
    Can e q c (service e q c) :=
  (frontier he (le_min hc (div_nonneg hq he.le))).mpr le_rfl

theorem strict_gain (he : 0 < effort s r h) :
    1 < service (effort s r h) q c ↔
      1 < c ∧ h + (1-q) < s*(1-r) := by
  rw [service, lt_min_iff, lt_div_iff₀ he]
  unfold effort
  constructor <;> rintro ⟨hc,hv⟩ <;> exact ⟨hc,by linarith⟩

/-- Inverse check without division, including a free task. For x=10 and
    unchanged yield, a free task must cover at least 90% plus any overhead. -/
theorem target (hx : 0 ≤ x) :
    Can (effort s r h) q c x ↔ x ≤ c ∧ x*(1+h)-q ≤ x*s*(1-r) := by
  simp only [Can,hx,true_and,effort]
  constructor <;> rintro ⟨hc,hv⟩ <;> exact ⟨hc,by linarith⟩

theorem faster {r' : ℝ} (hs : 0 ≤ s) (hr : r' ≤ r)
    (ok : Can (effort s r h) q c x) : Can (effort s r' h) q c x := by
  refine ⟨ok.1,ok.2.1,le_trans (mul_le_mul_of_nonneg_left ?_ ok.1) ok.2.2⟩
  unfold effort
  linarith [mul_le_mul_of_nonneg_left hr hs]

theorem ceiling (he : 0 < e) (hcap : c*e ≤ q) : service e q c = c :=
  min_eq_left ((le_div_iff₀ he).mpr hcap)

/-- A fixed path for making extra units can be blocked even as the marginal
    price of one task tends to zero. -/
theorem free_fails (hs : 0 ≤ s) (hr : 0 ≤ r)
    (no : ¬ Can (effort s 0 h) q c x) : ¬ Can (effort s r h) q c x :=
  fun ok => no (faster hs hr ok)

/-- Service and profit differ. Pay for adoption only from realized output
    and other savings. Here v is the margin per additional accepted unit. -/
def worthwhile (old newQty v saving fee : ℝ) : Prop :=
    v*old < v*newQty + saving - fee

theorem break_even (old newQty v saving fee : ℝ) :
    worthwhile old newQty v saving fee ↔ fee < saving + (newQty-old)*v := by
  unfold worthwhile
  constructor <;> intro h <;> linarith

/-- Each extra output unit uses several other services independently.
    The complete test uses both ceilings, even if only one is tight. -/
theorem tandem (a b : ℝ) : Can e q (min a b) x ↔ Can e q a x ∧ Can e q b x := by
  simp only [Can, le_min_iff]
  constructor
  · rintro ⟨hx,⟨ha,hb⟩,hq⟩
    exact ⟨⟨hx,ha,hq⟩,hx,hb,hq⟩
  · rintro ⟨⟨hx,ha,hq⟩,_,hb,_⟩
    exact ⟨hx,⟨ha,hb⟩,hq⟩

/-- At equal time per item, give R staffed readings and F assessment slots.
    An observed mean resource vector is a scaling assumption, not a causal law. -/
def Admits (reads follow R F x : ℝ) : Prop :=
  0 ≤ x ∧ x*reads ≤ R ∧ x*follow ≤ F

/-- Two workflows with crossing per-unit resource requirements have
    opposite feasible sets for suitable fixed resource bundles. -/
theorem reversal {a b c d : ℝ} (fasterReads : a < b) (moreFollow : d < c)
    (hx : 0 < x) :
    (Admits a c (x*a) (x*c) x ∧ ¬ Admits b d (x*a) (x*c) x) ∧
    (Admits b d (x*b) (x*d) x ∧ ¬ Admits a c (x*b) (x*d) x) := by
  exact ⟨⟨⟨hx.le,le_rfl,le_rfl⟩,
    fun hn => (not_le.mpr (mul_lt_mul_of_pos_left fasterReads hx)) hn.2.1⟩,
    ⟨⟨hx.le,le_rfl,le_rfl⟩,
    fun hn => (not_le.mpr (mul_lt_mul_of_pos_left moreFollow hx)) hn.2.2⟩⟩

/-- A comparison of forecasts can survive uncertain parameters. The slow
    corner is feasible in a box. Dependence can make this test conservative. -/
theorem monotone {s' r' h' q' c' : ℝ} (hs0 : 0 ≤ s) (hs : s ≤ s')
    (hr : r' ≤ r) (hu : r ≤ 1) (hh : h' ≤ h) (hq : q ≤ q') (hc : c ≤ c')
    (ok : Can (effort s r h) q c x) : Can (effort s' r' h') q' c' x := by
  have temp := faster hs0 hr ok
  have cost : effort s' r' h' ≤ effort s r' h := by
    unfold effort
    linarith [mul_nonneg (sub_nonneg.mpr hs) (sub_nonneg.mpr (hr.trans hu))]
  exact ⟨ok.1,ok.2.1.trans hc,
    (mul_le_mul_of_nonneg_left cost ok.1).trans (temp.2.2.trans hq)⟩

theorem all_better (hs : 0 ≤ s) (hr : r ≤ 1) :
    (∀ a b k y z, s ≤ a → b ≤ r → k ≤ h → q ≤ y → c ≤ z →
      Can (effort a b k) y z x) ↔ Can (effort s r h) q c x := by
  exact ⟨fun hx => hx _ _ _ _ _ le_rfl le_rfl le_rfl le_rfl le_rfl,
    fun ok _ _ _ _ _ ha hb hk hy hz => monotone hs ha hb hr hk hy hz ok⟩

/-- Given two sequential stages taking shares s,t of the original effort,
    applying both time fractions saves their sum, not a product of speedups. -/
theorem separate (s t a b h : ℝ) :
    1-s-t+s*a+t*b+h = effort s a h + effort t b 0 - 1 := by
  unfold effort
  ring

/-- If adoption diverts k units of a one-unit budget, the remaining
    service test also charges this loss before more attempts are credited. -/
theorem investment (he : 0 < e) (hx : 0 ≤ x) (k : ℝ) :
    x ≤ service e ((1-k)*q) c ↔ x ≤ c ∧ x*e + k*q ≤ q := by
  rw [← frontier he hx]
  simp only [Can,hx,true_and]
  constructor <;> rintro ⟨hc,hv⟩ <;> exact ⟨hc,by linarith⟩

/-- Auditing a fraction a of the automated share 1-u leaves u+(1-u)a
    of the labeling work. The required labor saving can be priced in advance. -/
theorem audit (u a : ℝ) :
    u+(1-u)*a = 1-(1-u)*(1-a) := by ring

theorem review_budget (u a : ℝ) :
    Can (effort s (u+(1-u)*a) h) q c x ↔
      0 ≤ x ∧ x ≤ c ∧ x*(1+h) ≤ q+x*s*(1-u)*(1-a) := by
  unfold Can effort
  constructor <;> rintro ⟨hx,hc,hy⟩ <;> exact ⟨hx,hc,by linarith⟩

end
end ResearchLab.CapitalService
