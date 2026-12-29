import ResearchLab.Economics.Stock
import Mathlib.Tactic.NormNum

/-! The six measurements and time scale are constructed in
research/trade-stop/stock-fit.md. All rates are per normalized time unit. -/
namespace Studies.StockFit

open ResearchLab.Stock Set
noncomputable section

/-- An additive response for two suppliers (a,b) and two sites (x,y).
Only the fourth pair is unobserved. -/
structure Effects where
  a : ℝ
  b : ℝ
  x : ℝ
  y : ℝ

def target (v : Effects) := v.b + v.y

def pairLoss (pred center : ℝ) :=
  (pred - (center - 1/100))^2 + (pred - (center + 1/100))^2

def loss (v : Effects) :=
  pairLoss (v.a+v.x) 1 + pairLoss (v.a+v.y) (98/100) + pairLoss (v.b+v.x) (102/100)

def optimum : ℝ := 3/5000

/-- The arbitrary shift trades a supplier effect against a site effect.
The other parameter moves the missing cell by exactly d. -/
def witness (d shift : ℝ) : Effects :=
  ⟨shift, shift + 2/100 + 2*d/3, 1 - d/3 - shift, 98/100 + d/3 - shift⟩

theorem attained (d shift : ℝ) :
    target (witness d shift) = 1 + d ∧
    loss (witness d shift) = optimum + 2/3*d^2 := by
  constructor <;> dsimp [target, witness, loss, pairLoss, optimum] <;> ring

theorem least (v : Effects) : optimum ≤ loss v := by
  unfold optimum loss pairLoss
  nlinarith [sq_nonneg (v.a+v.x-1), sq_nonneg (v.a+v.y-98/100), sq_nonneg (v.b+v.x-102/100)]

theorem sharp_loss (v : Effects) :
    optimum + 2/3*(target v - 1)^2 ≤ loss v := by
  let r := v.a + v.x - 1
  let s := v.a + v.y - 98/100
  let t := v.b + v.x - 102/100
  have identity : loss v - (optimum + 2/3*(target v - 1)^2) =
      2/3*((r+s)^2 + (r+t)^2 + (s-t)^2) := by
    dsimp [r,s,t,loss,optimum,pairLoss,target]
    ring
  exact sub_nonneg.mp (identity.symm ▸ (by positivity : 0 ≤ (2:ℝ)/3*((r+s)^2+(r+t)^2+(s-t)^2)))

theorem rate_band (v : Effects) (h : loss v ≤ optimum + 1/1500000) :
    999/1000 ≤ target v ∧ target v ≤ 1001/1000 := by
  have hs := sharp_loss v
  constructor <;> nlinarith

/-- Two consecutive rational truncations of the hyperbolic tangent fraction.
The proofs use the signed differential residual alone. -/
def highD (c t : ℝ) := 945 + 420*c*t^2 + 15*c^2*t^4
def high (c t : ℝ) := (945*c*t + 105*c^2*t^3 + c^3*t^5) / highD c t
def lowD (c t : ℝ) := 10395 + 4725*c*t^2 + 210*c^2*t^4 + c^3*t^6
def low (c t : ℝ) := (10395*c*t + 1260*c^2*t^3 + 21*c^3*t^5) / lowD c t

theorem high_derivative (c t : ℝ) (hc : 0 < c) :
    HasDerivAt (high c) (c + c^6*t^10/(highD c t)^2 - high c t ^ 2) t := by
  have z := hasDerivAt_id' t
  have p := ((z.const_mul (945*c)).add ((z.fun_pow 3).const_mul (105*c^2))).add
    ((z.fun_pow 5).const_mul (c^3))
  have q := (((z.fun_pow 2).const_mul (420*c)).const_add 945).add
    ((z.fun_pow 4).const_mul (15*c^2))
  have d : highD c t ≠ 0 := by unfold highD; positivity
  convert p.fun_div q d using 1 <;> try rfl
  unfold high highD
  unfold highD at d
  norm_num
  field_simp
  ring

theorem low_derivative (c t : ℝ) (hc : 0 < c) :
    HasDerivAt (low c) (c - c^7*t^12/(lowD c t)^2 - low c t ^ 2) t := by
  have z := hasDerivAt_id' t
  have p := ((z.const_mul (10395*c)).add ((z.fun_pow 3).const_mul (1260*c^2))).add
    ((z.fun_pow 5).const_mul (21*c^3))
  have q := ((((z.fun_pow 2).const_mul (4725*c)).const_add 10395).add
    ((z.fun_pow 4).const_mul (210*c^2))).add ((z.fun_pow 6).const_mul (c^3))
  have d : lowD c t ≠ 0 := by unfold lowD; positivity
  convert p.fun_div q d using 1 <;> try rfl
  unfold low lowD
  unfold lowD at d
  norm_num
  field_simp
  ring

theorem sandwich {u x : ℝ → ℝ} {a b : ℝ} (hx : ResearchLab.Stock.Path u x) (ha : 0 < a) (hb : 0 < b)
    (rates : ∀ t ∈ Icc (0:ℝ) 1, a ≤ u t ∧ u t ≤ b) (t : ℝ) (ht : t ∈ Icc (0:ℝ) 1) :
    low a t ≤ x t ∧ x t ≤ high b t := by
  have l : ResearchLab.Stock.Path (fun s => a - a^7*s^12/(lowD a s)^2) (low a) := by
    refine ⟨by simp [low], ?_, fun s _ => low_derivative a s ha⟩
    intro s hs
    have h := hs.1
    unfold low lowD
    positivity
  have r : ResearchLab.Stock.Path (fun s => b + b^6*s^10/(highD b s)^2) (high b) := by
    refine ⟨by simp [high], ?_, fun s _ => high_derivative b s hb⟩
    intro s hs
    have h := hs.1
    unfold high highD
    positivity
  exact ⟨ordered l hx (fun s hs => (sub_le_self _ (by positivity)).trans (rates s hs).1) t ht,
    ordered hx r (fun s hs => (rates s hs).2.trans (le_add_of_nonneg_right (by positivity))) t ht⟩

/-- Pointwise width for a known rate. -/
theorem gap (c t : ℝ) (hc : 0 < c) :
    high c t - low c t = c^6*t^11 / (highD c t * lowD c t) := by
  unfold high low highD lowD
  field_simp
  ring

theorem nominal_precision (t : ℝ) (ht : t ∈ Icc (0:ℝ) 1) :
    high 1 t - low 1 t ≤ 1/9000000 := by
  rw [gap 1 t (by norm_num), div_le_iff₀ (by unfold highD lowD; positivity)]
  have a : 945 ≤ highD 1 t := by unfold highD; nlinarith [sq_nonneg (t^2)]
  have b : 10395 ≤ lowD 1 t := by unfold lowD; nlinarith [sq_nonneg (t^2),sq_nonneg (t^3)]
  have h := mul_le_mul a b (by norm_num) (by linarith)
  have k : t^11 ≤ 1 := pow_le_one₀ ht.1 ht.2
  norm_num
  linarith

/-- Every rate inside the calibration interval clears the target, even if
its value changes continuously between successive observations. -/
theorem safe {u x : ℝ → ℝ} (hx : ResearchLab.Stock.Path u x)
    (h : ∀ t ∈ Icc (0:ℝ) 1, 999/1000 ≤ u t ∧ u t ≤ 1001/1000) :
    761003/1000000 < x 1 ∧ x 1 < 762185/1000000 := by
  obtain ⟨l,r⟩ := sandwich hx (by norm_num) (by norm_num) h 1 (by simp)
  constructor
  · exact lt_of_lt_of_le (by norm_num [low, lowD]) l
  · exact lt_of_le_of_lt r (by norm_num [high, highD])

/-- The fitted constant rate must persist over the whole operating period. -/
theorem fitted_stock (v : Effects) (fit : loss v ≤ optimum + 1/1500000)
    (x : ℝ → ℝ) (hx : ResearchLab.Stock.Path (fun _ => target v) x) :
    761/1000 < x 1 := by
  exact lt_trans (by norm_num) (safe hx fun _ _ => rate_band v fit).1

theorem below_target : exactStock (99899/100000) 1 < 761/1000 := by
  have hx := exists_constant (99899/100000) (by norm_num)
  have h := sandwich (a := 99899/100000) (b := 99899/100000) hx (by norm_num)
    (by norm_num) (fun _ _ => ⟨le_rfl, le_rfl⟩) 1 (by simp)
  exact lt_of_le_of_lt h.2 (by norm_num [high, highD])

/-- A 1% relaxation of the radius can reverse the decision. The witness
includes an actual differentiable path, not just a gap between bounds. -/
theorem miss :
    ∃ v x, loss v = optimum + 2/3*(101/100000)^2 ∧
      ResearchLab.Stock.Path (fun _ => target v) x ∧ x 1 < 761/1000 := by
  let v := witness (-(101/100000)) 0
  have r : target v = 99899/100000 := by norm_num [target, v, witness]
  have hx := exists_constant (99899/100000) (by norm_num)
  refine ⟨v, _, ?_, by rw [r]; exact hx, ?_⟩
  · rw [(attained _ _).2]
    ring
  exact below_target

/-- A small effect specific to the unobserved pairing leaves the six
measurements untouched. At the low end of the original fit it suffices. -/
theorem interaction :
    ∃ v x, loss v ≤ optimum + 1/1500000 ∧
      ResearchLab.Stock.Path (fun _ => target v - 1/100000) x ∧ x 1 < 761/1000 := by
  let v := witness (-(1/1000)) 0
  have r : target v - 1/100000 = 99899/100000 := by norm_num [target, v, witness]
  have hx := exists_constant (99899/100000) (by norm_num)
  refine ⟨v, _, ?_, by rw [r]; exact hx, ?_⟩
  · rw [(attained _ _).2]
    norm_num
  exact below_target

end
end Studies.StockFit
