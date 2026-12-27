import ResearchLab.Economics.RealTerms

/-! Positive supplies, no domestic use of withheld service. Each national
seller can coordinate its own quantity, taking the other one as given.
The price then clears the two consumption markets as in RealTerms. -/
namespace ResearchLab.NationalSupply
open ResearchLab.RealTerms
noncomputable section

def income (s t x y : ℝ) := 2*x*y*(s*y+t*x)/(y+x)^2
def best (s t x y cap : ℝ) : Prop :=
  0 < x ∧ x ≤ cap ∧ ∀ z : ℝ, 0 < z → z ≤ cap → income s t z y ≤ income s t x y
def equilibrium (s t cap x y : ℝ) : Prop :=
  best s t x y cap ∧ best s t y x 1

theorem units {x y : ℝ} (hx : 0 < x) (hy : 0 < y) (s t : ℝ) :
    income s t x y = y * realIncome (x/y) s t := by
  unfold income realIncome
  field_simp

theorem difference {x z y : ℝ} (hx : 0 < x) (hz : 0 < z) (hy : 0 < y) (s t : ℝ) :
    income s t z y - income s t x y =
      y^2*(z-x)*((s*y-(s-2*t)*z)*(y+x)+(s*y-(s-2*t)*x)*(y+z)) /
      ((y+z)^2*(y+x)^2) := by
  unfold income
  field_simp
  ring

theorem earlier {x z y s t : ℝ} (hy : 0 < y) (hx : 0 < x) (lt : x < z)
    (hd : 0 < s-2*t) (before : z ≤ s/(s-2*t)*y) : income s t x y < income s t z y := by
  have hz : 0 < z := hx.trans lt
  have h : (s-2*t)*z ≤ s*y := by
    rw [div_mul_eq_mul_div, le_div_iff₀ hd, mul_comm z] at before
    exact before
  have h₁ : 0 ≤ s*y-(s-2*t)*z := sub_nonneg.mpr h
  have h₂ : 0 < s*y-(s-2*t)*x := sub_pos.mpr ((mul_lt_mul_of_pos_left lt hd).trans_le h)
  have h₃ : 0 < z-x := sub_pos.mpr lt
  rw [← sub_pos, difference hx hz hy]
  positivity

theorem later {x z y s t : ℝ} (hy : 0 < y) (hx : 0 < x) (lt : x < z)
    (hd : 0 < s-2*t) (after : s/(s-2*t)*y ≤ x) : income s t z y < income s t x y := by
  have hz : 0 < z := hx.trans lt
  have h : s*y ≤ (s-2*t)*x := by
    rw [div_mul_eq_mul_div, div_le_iff₀ hd, mul_comm x] at after
    exact after
  have h₁ : 0 ≤ (s-2*t)*x-s*y := sub_nonneg.mpr h
  have h₂ : 0 < (s-2*t)*z-s*y := sub_pos.mpr (h.trans_lt (mul_lt_mul_of_pos_left lt hd))
  have h₃ : 0 < z-x := sub_pos.mpr lt
  rw [← sub_pos, difference hz hx hy, ← neg_sub z x,
    ← neg_sub ((s-2*t)*x), ← neg_sub ((s-2*t)*z), neg_mul, neg_mul, ← neg_add, mul_neg,
    mul_neg, neg_mul, neg_neg]
  positivity

theorem choice {s t y cap : ℝ} (hy : 0 < y) (hc : 0 < cap) (ht : 0 ≤ t)
    (hd : 0 < s-2*t) (x : ℝ) :
    best s t x y cap ↔ x = min cap (s/(s-2*t)*y) := by
  have hs : 0 < s := by linarith
  let m := min cap (s/(s-2*t)*y)
  have pm : 0 < m := by unfold m; positivity
  have mx : m ≤ cap := min_le_left ..
  have my : m ≤ s/(s-2*t)*y := min_le_right ..
  have strict (z : ℝ) (hz : 0 < z) (hc' : z ≤ cap) (ne : z ≠ m) :
      income s t z y < income s t m y := by
    rcases ne.lt_or_gt with lt | gt
    · exact earlier hy hz lt hd my
    · apply later hy pm gt hd
      by_contra! h
      exact (lt_irrefl m) (lt_min (gt.trans_le hc') h)
  constructor
  · rintro ⟨hx, le, h⟩
    by_contra ne
    exact (not_lt.mpr (h m pm mx)) (strict x hx le ne)
  · rintro rfl
    refine ⟨pm, mx, ?_⟩
    intro z hz h
    by_cases eq : z = m
    · rw [eq]
    exact (strict z hz h eq).le

/-- With pure domestic ownership every positive matched quantity is stable. -/
theorem home {cap x y : ℝ} (hc : 1 ≤ cap) (hx : 0 < x) (hy : 0 < y) :
    equilibrium 1 0 cap x y ↔ x = y ∧ y ≤ 1 := by
  have pc : 0 < cap := by linarith
  unfold equilibrium
  rw [choice hy pc (by norm_num) (by norm_num), choice hx (by norm_num) (by norm_num) (by norm_num)]
  norm_num
  constructor
  · rintro ⟨a, b⟩
    have h := b.le.trans (min_le_left _ _)
    exact ⟨a.trans (min_eq_right (h.trans hc)), h⟩
  · rintro ⟨rfl,h⟩
    rw [min_eq_right (h.trans hc), min_eq_right h]
    exact ⟨rfl,rfl⟩

theorem reciprocal {cap x y s t : ℝ} (hc : 1 ≤ cap) (hx : 0 < x) (hy : 0 < y)
    (ht : 0 < t) (hd : 0 < s-2*t) :
    equilibrium s t cap x y ↔ x = min cap (s/(s-2*t)) ∧ y = 1 := by
  have pc : 0 < cap := by linarith
  unfold equilibrium
  rw [choice hy pc ht.le hd, choice hx (by norm_num) ht.le hd]
  let r := s/(s-2*t)
  have hr : 1 < r := by unfold r; rw [lt_div_iff₀ hd]; linarith
  constructor
  · rintro ⟨a, b⟩
    have h := b.le.trans (min_le_left _ _)
    have yx : y ≤ x := by
      rw [a]
      exact le_min (h.trans hc) (le_of_lt (lt_mul_of_one_lt_left hy hr))
    have yy : y = 1 := by
      by_contra ne
      have hy' : y < 1 := lt_of_le_of_ne h ne
      have gt : y < min 1 (r*x) := lt_min hy' (yx.trans_lt (lt_mul_of_one_lt_left hx hr))
      exact (not_lt.mpr b.ge) gt
    rw [yy, mul_one] at a
    exact ⟨a,yy⟩
  · rintro ⟨rfl,rfl⟩
    rw [mul_one]
    have u : 1 ≤ r * min cap r := one_le_mul_of_one_le_of_one_le hr.le (le_min hc hr.le)
    exact ⟨rfl, (min_eq_left u).symm⟩

end
end ResearchLab.NationalSupply
