import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Capacity, occupancy and accepted-output cost have different units.
    Service is limited by the number of slots and a common work budget.
    Each completed bundle is accepted at the same quality floor. -/

namespace ResearchLab.Serving

def fits (slots work rate active : ℕ) : Prop :=
  active ≤ slots ∧ active*rate ≤ work

def live (slots work rate : ℕ) : ℕ := min slots (work/rate)

variable {m w r n : ℕ}

theorem frontier (h : 0 < r) : fits m w r n ↔ n ≤ live m w r := by
  rw [fits, live, Nat.le_min, Nat.le_div_iff_mul_le h]

theorem full (h : 0 < r) : live m w r = m ↔ m*r ≤ w := by
  rw [live, min_eq_left_iff, Nat.le_div_iff_mul_le h]

theorem tipping (h : 0 < r) : live m w r < m ↔ w < m*r := by
  rw [← not_le, ← frontier h, fits]
  simp

noncomputable section

/-- If each cost is measured per identical accepted job and each factor
    uses the previous configuration as its baseline, the product is exact. -/
theorem compound (a b c d x y z : ℝ)
    (first : a = x*b) (second : b = y*c) (third : c = z*d) :
    a = x*y*z*d := by
  rw [first,second,third]
  ring

/-- Improving both implementations' metered costs by the same factor
    leaves their relative cost unchanged. Fixed expenditures are excluded. -/
theorem cancel (a b x k : ℝ) (hk : 0 < k) :
    a/k = x*(b/k) ↔ a = x*b := by
  rw [← mul_div_assoc, div_left_inj' hk.ne']

def charge (build perRun reruns : ℝ) : ℝ := build+perRun*reruns

theorem cheaper (one init each times : ℝ) :
    charge init each times < one * times ↔ init < (one-each)*times := by
  unfold charge
  constructor <;> intro h <;> linarith

theorem cannot (one init each times : ℝ) (no : one ≤ each) (hb : 0 ≤ init)
    (n : 0 ≤ times) : one*times ≤ charge init each times := by
  unfold charge
  exact (mul_le_mul_of_nonneg_right no n).trans (le_add_of_nonneg_left hb)

/-- A residual cost that cannot be removed sets a ceiling on the ratio. -/
theorem floor (old factor residual newCost : ℝ)
    (hx : 0 ≤ factor) (h : residual ≤ newCost) (hit : factor*newCost ≤ old) :
    factor*residual ≤ old := (mul_le_mul_of_nonneg_left h hx).trans hit

/-- Pooled throughput for one workflow can survive at most this much
    previously unmeasured effort. Leave the other workflow's charge free. -/
theorem review (oldWork newWork oldTime newTime oldExtra newExtra : ℝ)
    (ho : 0 < oldTime+oldExtra) (hn : 0 < newTime+newExtra) :
    oldWork/(oldTime+oldExtra) < newWork/(newTime+newExtra) ↔
      oldWork*newExtra < newWork*oldTime - oldWork*newTime + newWork*oldExtra := by
  rw [div_lt_div_iff₀ ho hn]
  constructor <;> intro h <;> linarith

end
end ResearchLab.Serving
