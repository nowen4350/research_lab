import ResearchLab.Economics.CapitalService
import ResearchLab.Economics.Serving
import Mathlib.Tactic.NormNum

namespace Studies.EffectiveCapital

open ResearchLab.CapitalService

/-- The task becomes free. No nonmonetary premium, no loss of yield.
    A tenfold increase still requires freeing 90% plus all added overhead. -/
theorem tenfold (s h c : ℝ) :
    Can (effort s 0 h) 1 c 10 ↔ 10 ≤ c ∧ 9/10+h ≤ s := by
  rw [target (by norm_num)]
  constructor <;> rintro ⟨hc,hs⟩ <;> exact ⟨hc,by linarith⟩

theorem accelerator (x : ℝ) (hx : 0 ≤ x) :
    Can (effort (1/5) (35/100) (3/100)) 1 (21/20) x ↔ x ≤ 21/20 := by
  rw [frontier (by norm_num [effort]) hx]
  norm_num [service,effort]

/-- Reviewing 2% of automatically labeled events is a scenario, not a
    measured auditing policy. Parameter slices match the paper's coverages. -/
theorem field (x : ℝ) (hx : 0 ≤ x) :
    (Can (effort (4/5) (7/1000+(1-7/1000)*(1/50)) (1/100)) 1 10 x ↔
      x ≤ 15625/3617) ∧
    (Can (effort (4/5) (1109/8000+(1-1109/8000)*(1/50)) (1/100)) 1 10 x ↔
      x ≤ 500000/167341) := by
  constructor <;> rw [frontier (by norm_num [effort]) hx] <;> norm_num [service, effort]

/-- Fixed mean resource requirements with no claim about true rates.
    Crossing means are enough to reverse the feasible workflow. -/
theorem reads_and_meetings (x : ℝ) (hx : 0 < x) :
    (Admits (61248/53043) (2023/53043) (x*(61248/53043)) (x*(2023/53043)) x ∧
     ¬ Admits (109692/52872) (1958/52872) (x*(61248/53043)) (x*(2023/53043)) x) ∧
    (Admits (109692/52872) (1958/52872) (x*(109692/52872)) (x*(1958/52872)) x ∧
     ¬ Admits (61248/53043) (2023/53043) (x*(109692/52872)) (x*(1958/52872)) x) :=
  reversal (by norm_num) (by norm_num) hx

theorem ceilings (x : ℕ) :
    (x*61248 ≤ 109692*53043 ↔ x ≤ 94997) ∧
    (x*2023 ≤ 1958*53043 ↔ x ≤ 51338) ∧
    (x*1110 ≤ 1027*53043 ↔ x ≤ 49076) := by
  omega

/-- Unpriced time per retained issue, in minutes, in each arm of the
    late METR subset. Work units are the no-access estimates. -/
theorem revisions (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    61300/(65001+348*b) < 72174/(75655+425*a) ↔
      a < 26865337/13026250 + (6279138/6513125)*b := by
  rw [ResearchLab.Serving.review 61300 72174 65001 75655 (348*b) (425*a)
     (by linarith) (by linarith)]
  constructor <;> intro h <;> linarith

theorem hidden_time (a : ℝ) (ha : 0 ≤ a) :
    61300/65001 < 72174/(75655+425*a) ↔ a < 26865337/13026250 := by
  simpa using revisions a 0 ha le_rfl

end Studies.EffectiveCapital
