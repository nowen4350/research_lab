import ResearchLab.Economics.GrowthTrade
import ResearchLab.Economics.Saving
import ResearchLab.Economics.Recurring

/-! Arithmetic applications. Rational rows use numerator then denominator
except turnover, which is integral. Exact solver bounds are checked separately
by transition.py and assurance.py. -/
namespace Studies.GrowthCases
open ResearchLab Recurring

def comparison : List (String × List Nat) := [
    ("turnover", [1024, 2024, 11024, 1024, 2048, 1048576]),
    ("choices", [11, 12, 11, 10, 3, 4, 3, 2]),
    ("three", [3, 2]),
    ("trade", [3, 2, 1, 1, 3, 2, 3, 2, 3, 2, 3, 1, 1, 2, 3, 2]),
    ("comparison", [14274781551, 3125000000, 14274781551, 3125000000, 10953275301, 3125000000, 531441, 1000000, 17596287801, 15625000000, 17596287801, 7812500000]),
    ("cases", [52788863403, 15625000000, 24923919, 5000000, 52788863403, 15625000000, 1045034899, 210000000, 75925689187, 17089843750, 15, 17]),
    ("ages", [1166182137, 250000000, 178421762207, 38250000000, 52788863403, 15625000000]),
    ("half", [10556231283, 4096000000, 384939087093364101604298781576085609, 77364321596085933901020223683000000, 74707157, 15000000, 5314683, 1000000]),
    ("intensity", [1183, 3520, 2319658761212729, 13361021307200900, 867, 5000])]

theorem copies :
    stock (1/1000) 10 = 1024 ∧ stock (1/1000) 11 = 2024 ∧
    stock (1/1000) 20 = 11024 ∧ stock 0 10 = 1024 ∧
    stock 0 11 = 2048 ∧ stock 0 20 = 1048576 := by
  have same : stock (1/1000) 10 = 1024 := by
    rw [early (by norm_num) (by norm_num)]
    norm_num
  have eq : ∀ n, stock (1/1000) (10+n) = 1024 + n*1000 := by
    intro n
    induction n with
    | zero => simpa using same
    | succ n ih =>
      rw [← Nat.add_assoc,stock,ih,if_neg (by norm_num),min_eq_right (by
        norm_num
        linarith [(by positivity : 0 ≤ (n:ℝ))])]
      push_cast
      ring
  exact ⟨same,by have h := eq 1; norm_num at h; exact h,
    by have h := eq 10; norm_num at h; exact h,
    by rw [early le_rfl (by norm_num)];norm_num,
    by rw [early le_rfl (by norm_num)];norm_num,
    by rw [early le_rfl (by norm_num)];norm_num⟩

theorem services :
    Saving.plan 1 (6/5) (1/2) (11/12) (11/10) ∧
    Saving.plan 1 2 (1/2) (3/4) (3/2) ∧
    (3/4 : ℝ) < 11/12 ∧ (11/12 : ℝ)*(11/10) < 3/4*(3/2) ∧
    (∀ x : ℝ, (11/12 < x*(3/4)) ↔ 11/9 < x) ∧ Saving.plan 1 2 (1/4) 1 1 := by
  norm_num [Saving.plan]
  intro x
  constructor <;> intro <;> linarith

theorem inverse :
    (1:ℝ)/(1/6+1/3) = 2 ∧ (1:ℝ)/(1/6+1/3+1/6) = 3/2 ∧
    (1:ℝ)/(1/6+2/3) = 6/5 ∧ (1:ℝ)/(1/2+1/3) = 6/5 := by norm_num

theorem direction :
    GrowthTrade.frontier (1/3) = 3/2 ∧
    (1/3:ℝ)*(6-3/2)/(3/2) = 1 ∧ (1:ℝ)*(6-3/2)/(3/2) = 3 ∧
    (3/2:ℝ)/(2*(1/3)*(3-3/2)) = 3/2 ∧ (3/2:ℝ)/(2*1*(3-3/2)) = 1/2 ∧
    (6-3/2:ℝ)/(2*(3-3/2)) = 3/2 := by
  have sq : Real.sqrt ((1/3)^2+8*(1/3)) = 5/3 := by
    rw [Real.sqrt_eq_iff_eq_sq] <;> norm_num
  unfold GrowthTrade.frontier
  rw [if_neg (by norm_num),sq]
  norm_num

/-- Squared minimum product condition with a common design bill d and an
extra wait n. The normal delivery fractions here are one. -/
noncomputable def minimum (d : ℝ) (n : ℕ) :=
  (9/10+1/(10*(5/6+2*d)))^(2*n) * ((1/6+d)*(1/3+d))/((1/2+d)*(2/3+d))

theorem condition :
    minimum (1/4) 1 = 1183/3520 ∧
    minimum (1/4000) 1 = 2319658761212729/13361021307200900 ∧
    minimum 0 1 = 867/5000 ∧
    minimum (1/4000) 1 < (1/2)^2 ∧ (1/2)^2 < minimum (1/4) 1 ∧
    (1/2)^2 < minimum 0 2 / (9/10)^4 ∧ minimum 0 2 < (1/2)^2 := by
  norm_num [minimum]

theorem reversal :
    minimum (1/4000) 8 < (48/100)^2 ∧ (48/100)^2 < minimum (1/4) 8 ∧
    minimum (1/4) 9 < (48/100)^2 ∧ (48/100)^2 < minimum (1/4000) 9 ∧
    minimum 0 45 < 1 ∧ 1 < minimum 0 46 := by
  norm_num [minimum]

/-- These implications compare the specific exact LP outputs. They do
not establish feasibility. The companion programs check both witnesses. -/
theorem distribution :
    let world : ℝ := 14274781551/3125000000
    let f : ℝ := 17596287801/15625000000
    let u : ℝ := 17596287801/7812500000
    let a : ℝ := 10953275301/3125000000
    let b : ℝ := 531441/1000000
    f+u < world ∧ f < a ∧ world-a < u ∧ b < f ∧ u < world-b := by norm_num

theorem crossing :
    let base : ℝ := 52788863403/15625000000
    let max1 : ℝ := 24923919/5000000
    let after : ℝ := 1045034899/210000000
    let relaxed : ℝ := 75925689187/17089843750
    let max2 : ℝ := 1166182137/250000000
    let protected2 : ℝ := 178421762207/38250000000
    (after-base)/(max1-base) > 994/1000 ∧ (relaxed-base)/(max1-base) > 66/100 ∧
    (protected2-base)/(max2-base) > 99/100 ∧ 88/100 < (15/17:ℝ) := by norm_num

end Studies.GrowthCases
