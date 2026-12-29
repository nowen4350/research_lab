import ResearchLab.Information.RankEnvelope

/-! Uniform concession cost up to H > 0. The response intensity is
t = (2/5)/H. Both changes of variables use a common reward across pairs. -/

namespace Studies.ResponseBound

open ResearchLab.RankEnvelope

noncomputable def score (b n v t r : ℝ) : ℝ :=
  b + n + (r - 2/5 * n) * min 1 (t * v)

/-- For t ≤ 1 use price r*t. The difference is affine in t at fixed price. -/
theorem unsaturated (b n v t r : ℝ) (hv : v ≤ 1) (ht : 0 ≤ t) (h : t ≤ 1) :
    score b n v t r = b + n + (r*t)*v - 2/5*n*v*t := by
  have le : t * v ≤ 1 := (mul_le_of_le_one_right ht hv).trans h
  unfold score
  rw [min_eq_right le]
  ring

/-- For t ≥ 1 put x = 1/t, keep price r and multiply scores by x.
The scale factor is strictly positive. -/
theorem saturated (b n v t r x : ℝ) (hx : 0 < x) (inv : x * t = 1) :
    x * score b n v t r = (b + n)*x + (r - 2/5*n)*min x v := by
  have h : x * min 1 (t * v) = min x v := by
    rw [mul_min_of_nonneg _ _ hx.le, mul_one, ← mul_assoc, inv, one_mul]
  unfold score
  rw [← h]
  ring

/-- A winning or tied selected item in a reciprocal-cost cell has a
witness at an endpoint or one of the two saturations. -/
theorem pair_contact (b n v c m u t r x lo hi : ℝ)
    (hx : 0 < x) (inv : x * t = 1) (left : lo ≤ x) (right : x ≤ hi)
    (wins : score c m u t r ≤ score b n v t r) :
    ∃ z, lo ≤ z ∧ z ≤ hi ∧ (z = lo ∨ z = hi ∨ z = v ∨ z = u) ∧
      0 ≤ (b+n-c-m)*z + (r-2/5*n)*min z v - (r-2/5*m)*min z u := by
  have w := mul_le_mul_of_nonneg_left wins hx.le
  rw [saturated _ _ _ _ _ x hx inv, saturated _ _ _ _ _ x hx inv] at w
  have ok : 0 ≤ curve (b+n-c-m) 0 [(r-2/5*n,v), (-(r-2/5*m),u)] x := by
    simp only [curve]
    linarith
  obtain ⟨z,l,h,where',won⟩ := contact _ _ _ _ _ _ left right ok
  simp only [List.map_cons, List.map_nil, List.mem_cons, List.not_mem_nil, or_false] at where'
  refine ⟨z,l,h,where',?_⟩
  simp only [curve] at won
  linarith

/-- For a comparison box, the payoff increases with net value even
if responding is certain. -/
theorem net_monotone (b n n' q r : ℝ) (hq : q ≤ 1) (le : n ≤ n') :
    b + n + (r-2/5*n)*q ≤ b + n' + (r-2/5*n')*q := by
  nlinarith [mul_nonneg (sub_nonneg.mpr le) (sub_nonneg.mpr hq)]

end Studies.ResponseBound
