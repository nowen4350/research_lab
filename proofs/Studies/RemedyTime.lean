import ResearchLab.Economics.Completion
import ResearchLab.Economics.Rework
import Mathlib.Tactic.NormNum

namespace Studies.RemedyTime
open ResearchLab.Completion

/-- Day 96 from receipt through first submission at day 125.
The upper bound cannot be improved without more observations. -/
def cameraRow (_ : Nat) : Record := ⟨96,125,26365⟩

theorem camera (x : Nat) :
    Fits {0} cameraRow 27185 180 x ↔ 26365 ≤ x ∧ x ≤ 27185 := by
  rw [feasible_iff _ _ _ _ _ (by simp [Ordered,cameraRow])]
  simp [Between,cameraRow,and_comm]

/-- The wiper report at day 195 caps completion at day 180.
All compatible camera histories beat every such wiper count. -/
theorem against_wipers (x y : Nat) (h : Fits {0} cameraRow 27185 180 x) (hy : y ≤ 6793) :
    Leads 1 10 27185 11688 x y := by
  exact easier 1 10 27185 11688 26365 6793 x y ((camera x).mp h).1 hy (by unfold Leads; decide)

/-- Replacing the amended population by the original smaller one is
adverse to the stated lead if all 7,170 closures are retained. -/
theorem trim (m : Nat) (hm : 11383 ≤ m) :
    Leads 1 10 27185 m 26365 7170 := by
  unfold Leads
  omega

theorem wiper_errors (k : Nat) :
    Leads 1 10 27185 11688 (26365-k) (min 11688 (6793+k)) ↔ k < 2360 := by
  rw [error_budget 1 10 27185 11688 26365 6793 k (by decide)]
  omega

/-- Which additional observation would determine the unsettled comparisons?
Keep the opposite endpoint adverse when only one count can be obtained. -/
theorem doors (x : Nat) :
    (Leads 1 10 7745 8204 x 3074 ↔ 3677 ≤ x) ∧
    (Leads 1 10 7745 8204 x 2979 ↔ 3587 ≤ x) := by
  unfold Leads
  omega

theorem lamps (y : Nat) :
    (Leads 1 10 5128 17260 5128 y ↔ y ≤ 15533) ∧
    (Leads 1 10 24214 27882 24107 y ↔ y ≤ 24970) ∧
    (Leads 1 10 24214 27882 24149 y ↔ y ≤ 25018) := by
  unfold Leads
  omega

/-- A physical inspection leads the mixed-route software campaign by
more than 20 points even under the smallest alternative denominator. -/
theorem bronco (n : Nat) (h : 44009 ≤ n) :
    Leads 2 10 53103 n 15679 3856 := by
  unfold Leads
  omega

/-- Illustrative effective counts under the two successive report pairs.
The filings do not supply the overlap between the two lists of closures. -/
theorem overlap (x : Nat) :
    (ResearchLab.Rework.Table 47046 10104 1651 1 x ↔ 8454 ≤ x ∧ x ≤ 10105) ∧
    (ResearchLab.Rework.Table 47046 11532 1651 42 x ↔ 9923 ≤ x ∧ x ≤ 11574) := by
  rw [ResearchLab.Rework.range _ _ _ _ _ (by decide) (by decide) (by decide),
    ResearchLab.Rework.range _ _ _ _ _ (by decide) (by decide) (by decide)]
  omega

/-- Equal weight across the six comparisons. Each reused campaign has
the same sign in both occurrences. No independence hypothesis is used. -/
theorem mean_floor (a b c d e f : ℝ)
    (ha : 3503/7745 - 3074/8204 ≤ a)
    (hb : 3503/7745 - 1313/7545 ≤ b)
    (hc : 26365/27185 - 6793/11688 ≤ c)
    (hd : 26365/27185 - 7170/12150 ≤ d)
    (he : 0 ≤ e)
    (hf : 24107/24214 - 1 ≤ f) :
    1866/10000 < (a+b+c+d+e+f)/6 ∧
    15/100 < (min a b + min c d + min e f)/3 := by
  have x : 77/1000 < min a b := lt_min (by linarith) (by linarith)
  have y : 379/1000 < min c d := lt_min (by linarith) (by linarith)
  have z : -5/1000 < min e f := lt_min (by linarith) (by linarith)
  constructor <;> linarith

/-- The analogous lower endpoints on the owner-notice clock give
less than the chosen hurdle on average. -/
theorem notice_floor :
    ((3503/7745 - 3074/8204) + (3503/7745 - 1513/7545)
      + (26365/27185 - 8761/11688) + (26365/27185 - 1)
      + 0 + (24149/24214 - 1)) / 6 < (1/10 : ℝ) := by
  norm_num

/-- The same camera report allows zero completions strictly after receipt.
It would be an error to interpret a lead at the deadline as a lead in new work. -/
theorem camera_growth (k : Nat) :
    Growth {0} cameraRow 27185 180 k ↔ k ≤ 27185 := by
  rw [growth_sharp _ _ _ _ _ (by decide) (by simp [cameraRow]) (by simp [Ordered,cameraRow])
    (by simp [already,pending,cameraRow])]
  simp [already,pending,cameraRow]

/-- Even if the first 1,703 Ocean completions predate receipt, at least
1,800 more are required. At the upper bound for pump replacements
the implied difference clears five points but falls short of ten. -/
theorem ocean_growth (k y : Nat) (first : 1703 + k ≥ 3503) (pump : y ≤ 1313) :
    Leads 5 100 7745 7545 k y ∧ ¬ Leads 1 10 7745 7545 1800 1313 := by
  exact ⟨easier 5 100 7745 7545 1800 1313 k y (by omega) pump (by unfold Leads; decide),
    by unfold Leads; decide⟩

/-- These are tests of new counts on fixed denominators only.
The Rivian bound additionally assumes the manufacturer's account. -/
theorem prior_caps (m k y : Nat) :
    (7181 + k ≤ 7745 → ¬ Leads 1 10 7745 m k y) ∧
    (5128 + k ≤ 5128 → ¬ Leads 1 10 5128 m k y) := by
  exact ⟨fun h => prior_limit 1 10 7745 m 7181 k y h (by decide),
    fun h => prior_limit 1 10 5128 m 5128 k y h (by decide)⟩

/-- The first limits above come from individual PDFs. The rest use
the quarterly archive, including the three formerly absent series. -/
theorem early_failure (f g : Nat → Nat) (inc : Monotone f) (up : Monotone g)
    (software : f 133 ≤ 3503) (handles : 2979 ≤ g 102) :
    ∀ d, 102 ≤ d → d ≤ 133 → ¬ Leads 1 10 7745 8204 (f d) (g d) := by
  exact nowhere 1 10 7745 8204 102 133 3503 2979 f g inc up software handles
    (by unfold Leads; decide)

/-- Each tuple gives the two populations, a lower count at day 223
and an upper count at day 476. The bound is deliberately uniform. -/
def limits : List (Nat × Nat × Nat × Nat) :=
  [(7745,8204,7549,4289), (7745,7545,7549,3791),
   (27185,11688,26742,10264), (27185,12150,26742,10539),
   (5128,17260,5128,12970), (24214,27882,24149,24086)]

theorem all_six (n m x y : Nat) (listed : (n,m,x,y) ∈ limits)
    (f g : Nat → Nat) (inc : Monotone f) (up : Monotone g)
    (software : x ≤ f 223) (hardware : g 476 ≤ y) :
    ∀ d, 223 ≤ d → d ≤ 476 → Leads 1 10 n m (f d) (g d) := by
  refine during 1 10 n m 223 476 x y f g inc up software hardware ?_
  have h : ∀ v ∈ limits, Leads 1 10 v.1 v.2.1 v.2.2.1 v.2.2.2 := by
    simp [limits,Leads]
  exact h _ listed

/-- The final adverse mean and the least favorable selection of one
comparison per manufacturer. These use the receipt clock. -/
theorem archive_mean (a b c d e f : ℝ)
    (ha : 3503/7745 - 3074/8204 ≤ a)
    (hb : 3503/7745 - 1313/7545 ≤ b)
    (hc : 26365/27185 - 6793/11688 ≤ c)
    (hd : 26365/27185 - 7170/12150 ≤ d)
    (he : 1 - 787/17260 ≤ e)
    (hf : 24107/24214 - 13951/27882 ≤ f) :
    4289/10000 < (a+b+c+d+e+f)/6 ∧
    3175/10000 < (min a b + min c d + min e f)/3 := by
  have x : 7759/100000 < min a b := lt_min (by linarith) (by linarith)
  have y : 37971/100000 < min c d := lt_min (by linarith) (by linarith)
  have z : 49522/100000 < min e f := lt_min (by linarith) (by linarith)
  constructor <;> linarith

theorem archive_notice :
    (24/100 : ℝ) < ((3503/7745 - 3074/8204) + (3503/7745 - 1513/7545)
      + (26742/27185 - 8761/11688) + (26742/27185 - 9006/12150)
      + (1 - 11172/17260) + (24149/24214 - 19745/27882))/6 := by
  norm_num

/-- A sensitivity check, not an estimate of false reports. Suppose the
March total and a hypothetical later coverage cap refer to the same test. -/
theorem ocean_missing {α : Type*} [DecidableEq α] (early late : Finset α)
    (record : early.card = 7549) (cap : 10000 * late.card ≤ 8650 * 7745) :
    850 ≤ (early \ late).card := by
  have bound := ResearchLab.Rework.absent early late 10000 8650 7745 cap
  omega

/-- For a nested cohort the later upper rate or the population would
have to change. Tolerance t is in basis points around 86 percent. -/
theorem ocean_nested (n t y : Nat) (carry : 7549 ≤ y)
    (cap : 10000 * y ≤ (8600 + t) * n) :
    (n = 7745 → 1147 ≤ t) ∧ (t = 50 → 8728 ≤ n) := by
  constructor
  · intro eq
    rw [eq] at cap
    omega
  · intro eq
    rw [eq] at cap
    omega

end Studies.RemedyTime
