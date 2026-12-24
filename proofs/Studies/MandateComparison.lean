import ResearchLab.Economics.Intensity
import ResearchLab.Information.RateAudit
import Mathlib.Tactic.NormNum

namespace Studies.MandateComparison

open ResearchLab.Intensity

/-- Hold binding status fixed in the 2025 annual plan. These are
indicator judgments, separate from the five-year plan's twenty rows. -/
theorem annual_threshold (k : Nat) :
    ResearchLab.RateAudit.CanErase 15 15 40 46 k ↔ 2 ≤ k := by
  rw [ResearchLab.RateAudit.erase_iff (by decide) (by decide)]
  simp only [show max 15 46 = 46 by decide]
  omega

/-- Five years at annualized real output growth of 5.4%, with total
energy up 24.2% over the whole period. Allow half a tenth of a percentage
point on each printed figure, including both endpoints. -/
theorem energy_bounds {g e : ℝ} (hg : 1.0535 ≤ g ∧ g ≤ 1.0545)
    (he : 1.2415 ≤ e ∧ e ≤ 1.2425) :
    0.0425 ≤ reduction e (g ^ 5) ∧ reduction e (g ^ 5) ≤ 0.0479 := by
  have gp : 0 < g := lt_of_lt_of_le (by norm_num) hg.1
  refine bounds (pow_pos gp 5) (pow_le_pow_left₀ (by norm_num) hg.1 5)
    (pow_le_pow_left₀ gp.le hg.2 5) (by norm_num) (by norm_num) ?_ ?_
  · exact he.2.trans (by norm_num)
  · exact le_trans (by norm_num) he.1

/-- Even the high end of the reported 17.7% intensity reduction
leaves total emissions higher under this range of real output growth.
Both series must cover the same time span and accounting basis. -/
theorem carbon_bounds {g r : ℝ} (hg : 1.0535 ≤ g ∧ g ≤ 1.0545)
    (hr : 0.1765 ≤ r ∧ r ≤ 0.1775) :
    1.067 ≤ (1 - r) * g ^ 5 ∧ (1 - r) * g ^ 5 ≤ 1.074 := by
  have gp : 0 < g := lt_of_lt_of_le (by norm_num) hg.1
  constructor
  · calc
      1.067 ≤ (1 - (0.1775 : ℝ)) * 1.0535 ^ 5 := by norm_num
      _ ≤ _ := mul_le_mul (sub_le_sub_left hr.2 1)
        (pow_le_pow_left₀ (by norm_num) hg.1 5) (by norm_num) (by linarith [hr.2])
  · calc
      (1 - r) * g ^ 5 ≤ (1 - (0.1765 : ℝ)) * 1.0545 ^ 5 :=
        mul_le_mul (sub_le_sub_left hr.1 1)
          (pow_le_pow_left₀ gp.le hg.2 5) (pow_nonneg gp.le 5) (by norm_num)
      _ ≤ _ := by norm_num

/-- China Statistical Yearbook 2026, tables 9-1 and 9-2, 2020 and 2025.
The unit is 10,000 tonnes of standard coal equivalent. The difference
between consumption and production does not identify net imports. -/
theorem growing_gap :
    402671 / (496514 : ℝ) < 513000 / 617000 ∧
      (496514 : ℝ) - 402671 < 617000 - 513000 := by
  rw [share_and_gap_iff (by norm_num) (by norm_num)]
  norm_num

/-- Prior plan, 2016–20. Permit either outcome for each of three
uncertain binding targets and four uncertain indicative targets. -/
theorem prior_threshold (k : Nat) :
    (∃ x y : Nat, x ≤ 3 ∧ y ≤ 4 ∧
      ResearchLab.RateAudit.CanErase (9 + x) 13 (4 + y) 12 k) ↔ 1 ≤ k := by
  rw [ResearchLab.RateAudit.possible_erase_iff (by decide) (by decide)]
  simp only [show max 13 12 = 13 by decide]
  omega

end Studies.MandateComparison
