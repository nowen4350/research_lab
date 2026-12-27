import ResearchLab.Economics.FirstMove

namespace Studies.UpgradeOrder
open ResearchLab.FirstMove

/-- The first row is the stock comparison. In the next six rows the first
column indicates a positive lead, followed by magnitude, gain when
following the opposite release, and own-order world gain, in billionths. -/
def comparison : List (String × List Nat) := [
    ("basis", [2344856, 408467, 16475685, 20373960, 28301625, 84682001, 117806078, 149268138]),
    ("US_open", [0, 3070002, 657732812, 654068159]),
    ("US_strategic", [1, 2374783, 566642043, 568134905]),
    ("US_phased", [1, 49098183, 223397375, 273509433]),
    ("CN_open", [0, 3664653, 657138160, 654068159]),
    ("CN_strategic", [1, 1763015, 565760122, 568405058]),
    ("CN_phased", [1, 48850094, 224411249, 272247469]),
    ("window", [4, 5, 6, 7, 8, 9, 10, 11]),
    ("cash", [4000000, 929998, 335347]),
    ("grid", [4, 2, 3, 0, 3, 6, 0, 0, 9]),
    ("delays", [328988, 442909, 771751, 1294754])]

def cell (r c : Nat) : Nat := ((comparison[r]?.map Prod.snd).getD [])[c]?.getD 0

noncomputable section

def us : ℝ := (cell 0 6 : ℝ) / (cell 0 6 + (cell 0 3 : ℝ))
def machine : ℝ := (cell 0 1 : ℝ) / (cell 0 1 + (cell 0 0 : ℝ))
def tailWeight : ℝ := (9/10 : ℝ)^36
def exposure (s t : ℝ) := (s-3*t)/(s+t)
def slope (s t : ℝ) := (1-tailWeight)*exposure s t - 2*tailWeight

theorem shares :
    us = 117806078/138180038 ∧ machine = 408467/2753323 := by
  have b : cell 0 6 = 117806078 ∧ cell 0 3 = 20373960 ∧
      cell 0 1 = 408467 ∧ cell 0 0 = 2344856 := by decide
  rcases b with ⟨a,c,d,e⟩
  unfold us machine
  rw [a,c,d,e]
  norm_num

theorem coefficients :
    2250/100000 ≤ tailWeight ∧ tailWeight ≤ 2253/100000 ∧
    3528/10000 ≤ slope us machine ∧ slope us machine ≤ 353/1000 ∧
    slope us machine < slope (1-machine) (1-us) := by
  rw [shares.1,shares.2]
  norm_num [slope,exposure,tailWeight]

/-- An interval proof over all real multipliers between the stated endpoints.
On the two outside rays we only need one willing leader. -/
theorem central (k : ℝ) (hk : 1 < k) :
    (4 ≤ k → k ≤ 11 →
      lead k us machine tailWeight < 0 ∧ lead k (1-machine) (1-us) tailWeight < 0) ∧
    (k ≤ 3 ∨ 12 ≤ k → 0 < lead k us machine tailWeight) := by
  obtain ⟨a,b,c,d,e⟩ := coefficients
  have pos : 0 < k := by linarith
  have u : 0 < us+machine := by rw [shares.1,shares.2]; norm_num
  have v : 0 < 1-machine+(1-us) := by rw [shares.1,shares.2]; norm_num
  have exp (x y : ℝ) : gate (exposure x y) k tailWeight =
      tailWeight*k^2 - slope x y*k + 1 := by unfold gate slope; ring
  constructor
  · intro low high
    have negative : tailWeight*k^2 - slope us machine*k + 1 < 0 := by
      nlinarith [mul_le_mul_of_nonneg_right b (sq_nonneg k),
        mul_le_mul_of_nonneg_right c pos.le,
        mul_nonneg (sub_nonneg.mpr low) (sub_nonneg.mpr high)]
    rw [reluctant hk u,reluctant hk v]
    change gate (exposure us machine) k tailWeight < 0 ∧
      gate (exposure (1-machine) (1-us)) k tailWeight < 0
    rw [exp,exp]
    exact ⟨negative,by linarith [mul_lt_mul_of_pos_right e pos]⟩
  · intro outside
    have gatepos : 0 < gate (exposure us machine) k tailWeight := by
      rw [exp]
      have h := mul_le_mul_of_nonneg_right a (sq_nonneg k)
      have j := mul_le_mul_of_nonneg_right d pos.le
      rcases outside with lo|hi
      · nlinarith [sq_nonneg (k-3)]
      · nlinarith [sq_nonneg (k-12)]
    have rhs := mul_pos (mul_pos (sub_pos.mpr hk) (div_pos u (by norm_num : (0:ℝ)<2))) gatepos
    have eq := factor (q:=tailWeight) pos u
    unfold exposure at rhs
    rw [← eq] at rhs
    exact (mul_pos_iff_of_pos_right (by positivity : 0 < (1+k)^2)).mp rhs

theorem integer_window {n : ℕ} (h : 2 ≤ n) :
    (lead n us machine tailWeight < 0 ∧ lead n (1-machine) (1-us) tailWeight < 0) ↔
    4 ≤ n ∧ n ≤ 11 := by
  have r := central (n:ℝ) (by exact_mod_cast (show 1 < n by omega))
  constructor
  · intro bad
    by_contra! outside
    have f : n ≤ 3 ∨ 12 ≤ n := by omega
    have z := r.2 (by exact_mod_cast f)
    exact (not_lt_of_ge z.le) bad.1
  · rintro ⟨lo,hi⟩
    exact r.1 (by exact_mod_cast lo) (by exact_mod_cast hi)

/-- Rounded leader changes are farther than one tick from zero.
Only the sign is used. The transfer is paid at the first date. -/
theorem opening :
    cell 1 0 = 0 ∧ cell 4 0 = 0 ∧ cell 1 1 > 1 ∧ cell 4 1 > 1 ∧
    cell 2 0 = 1 ∧ cell 5 0 = 1 ∧ cell 2 1 > 1 ∧ cell 5 1 > 1 ∧
    cell 3 0 = 1 ∧ cell 6 0 = 1 ∧ cell 3 1 > 1 ∧ cell 6 1 > 1 ∧
    cell 2 3 < cell 1 3 ∧ cell 5 3 < cell 4 3 ∧
    cell 8 0 = cell 1 1 + cell 8 1 ∧ cell 8 0 = cell 4 1 + cell 8 2 ∧
    cell 8 1 > 1 ∧ cell 8 2 > 1 ∧ cell 8 0 < cell 1 3 ∧ cell 8 0 < cell 4 3 := by decide

theorem sensitivity :
    cell 9 0 = 4 ∧ cell 9 1 = 2 ∧ cell 9 2 = 3 ∧
    cell 9 3 = 0 ∧ cell 9 6 = 0 ∧ cell 9 8 = 9 ∧
    cell 10 2 < 1000000 ∧ 1000000 < cell 10 3 := by decide

end
end Studies.UpgradeOrder
