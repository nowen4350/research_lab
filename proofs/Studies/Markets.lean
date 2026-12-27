import ResearchLab.Economics.MarketOverlap
import Mathlib.Tactic.NormNum

namespace Studies.Markets
open ResearchLab.MarketOverlap Finset

/-- Tests on published computer-service estimates, expressed in dollars.
The two products in each share denominator use common destinations. -/
theorem calls :
    20378769234 < 10 * (3386581267 : ℕ) ∧
    95793361191 * (28198929435 : ℕ) < 2 * 1555634768078374161249 ∧
    1555634768078374161249 * 26871090790 * (8827692361 : ℕ) <
      142233608843045992637 * 95793361191 * 28198929435 ∧
    2 * (1131739631 : ℕ) < 20378769234 ∧
    (129504528 : ℕ) < 160763733 ∧ (160763733 : ℕ) < 407749632 := by decide

/-- Fractions of reassigned 2025 third-country sales. The transfer must
move at least this much share to reach the corresponding equality. -/
theorem moves :
    75890 * 95793361191 * (28198929435 : ℕ) <
      1000000 * 1555634768078374161249 - 500000 * 95793361191 * 28198929435 ∧
    23721 * 95793361191 * 28198929435 * 26871090790 * (8827692361 : ℕ) <
      1000000 * 142233608843045992637 * 95793361191 * 28198929435 -
      1000000 * 1555634768078374161249 * 26871090790 * 8827692361 := by decide

/-- In the two sets of non-common destinations, a positive score requires a
decline in US share and a Chinese gain, both at the initial market scale. -/
theorem cannot_win {ι : Type*} (plus minus : Finset ι)
    (a b x y : ι → ℝ)
    (blocked : ∀ i ∈ plus, a i ≤ x i ∨ y i ≤ b i) :
    (∑ i ∈ plus, shift (a i) (b i) (x i) (y i)) ≤
      ∑ i ∈ minus, shift (a i) (b i) (x i) (y i) := by
  have h : ∑ i ∈ plus, shift (a i) (b i) (x i) (y i) ≤ 0 := by
    apply sum_nonpos
    intro i hi
    apply le_of_not_gt
    rw [positive_iff]
    rcases blocked i hi with h|h
    · exact fun ⟨u,_⟩ => (not_lt.mpr h) u
    · exact fun ⟨_,v⟩ => (not_lt.mpr h) v
  exact h.trans (sum_nonneg (fun i _ => le_max_left _ _))

theorem still_loses {ι : Type*} (plus minus : Finset ι)
    (a b x y : ι → ℝ)
    (blocked : ∀ i ∈ plus, a i ≤ x i ∨ y i ≤ b i)
    (d : ι) (hd : d ∈ minus) (fall : x d < a d) (rise : b d < y d) :
    (∑ i ∈ plus, shift (a i) (b i) (x i) (y i)) <
      ∑ i ∈ minus, shift (a i) (b i) (x i) (y i) := by
  have h := cannot_win plus ∅ a b x y blocked
  rw [sum_empty] at h
  have hp := (positive_iff _ _ _ _).mpr (And.intro fall rise)
  exact h.trans_lt (hp.trans_le (single_le_sum
    (f := fun i => shift (a i) (b i) (x i) (y i)) (fun _ _ => le_max_left _ _) hd))

/-- If no destination gains more than D, an initial gap of at least D
blocks the move even when its US share falls. Demand may differ by year. -/
theorem blocked (c y next before after D : ℝ)
    (size : 0 ≤ before) (shifted : y ≤ next + D)
    (gap : (next + D) * before ≤ c * after) : y * before ≤ c * after :=
  (mul_le_mul_of_nonneg_right shifted size).trans gap

/-- The proof uses rational thresholds in USD millions. The first
whole dollar beyond the second threshold is USD 204,900,239. -/
theorem amount :
    51013098 * (8558379573000000 : ℕ) <
      1000000 * 436589461985304347 ∧
    1000000 * (436589461985304347 : ℕ) < 51013099 * 8558379573000000 ∧
    204900238 * (5114820341000000 : ℕ) <
      1000000 * 1048027908884236171 ∧
    1000000 * (1048027908884236171 : ℕ) < 204900239 * 5114820341000000 := by decide

def comparison : List (String × List Nat) :=
  [("2015",[26871090790,8827692361,142233608843045992637]),
   ("2025",[95793361191,28198929435,1555634768078374161249]),
   ("comparison",[20378769234,3386581267,1131739631]),
   ("rule",[129504528,160763733,407749632]),
   ("thresholds",[436589461985304347,8558379573000000,1048027908884236171,
                  5114820341000000,204900239])]

end Studies.Markets
