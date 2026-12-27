import ResearchLab.Economics.ScoreBlend
import Mathlib.Tactic.NormNum

/-! An ex post comparison on 1,792 fixed rows. Model order is pressure,
prices, physical, USA, history, then context where needed. The archived
aggregate inequalities and moments are premises, not observations proved in Lean. -/

namespace Studies.WarningBlend

open Finset ResearchLab.ScoreBlend

def logRow (j : Fin 5) : ℕ × ℕ × ℕ × ℕ :=
  match j.val with
  | 0 => (4819435146719,9,337920870291,128990)
  | 1 => (4651527337962,10,1300744256,454030)
  | 2 => (5067288100383,10,380926303060,84435)
  | 3 => (3896125496925,8,328712296288,55132)
  | _ => (668476523257,1,668476523257,8601555)

def squareRow (j : Fin 4) : ℕ × ℕ × ℕ × ℕ :=
  match j.val with
  | 0 => (96846711755680702010,1,5184521290360050965,37002697062578760408041555424193348006060)
  | 1 => (94261510180315288122,1,5612972814584651104,35919048011328875883056135646269959933178)
  | 2 => (98414134214207286973,1,7884471514456720505,37158944365120679502102386078212465111831)
  | _ => (74844395515649995268,1,3305764314398886135,28714754561706601740230481346626919538826)

def a : ℕ := 169196687188549835734
def b : ℕ := 391132545471728721537
def unit : ℕ := 10000000000
def scale : ℕ := 1000000000000

private def packed (c : ℕ × ℕ × ℕ × ℕ) := [c.1,c.2.1,c.2.2.1,c.2.2.2]

def comparison : List (String × List Nat) :=
  [("history",[1792,unit,scale,1000000,a,b]),
   ("pressure_log", packed (logRow 0)),
   ("prices_log", packed (logRow 1)),
   ("physical_log", packed (logRow 2)),
   ("usa_log", packed (logRow 3)),
   ("history_log", packed (logRow 4)),
   ("pressure_brier", packed (squareRow 0)),
   ("prices_brier", packed (squareRow 1)),
   ("physical_brier", packed (squareRow 2)),
   ("usa_brier", packed (squareRow 3))]

theorem log_margins : ∀ j, 0 < (logRow j).1 ∧ 0 < (logRow j).2.2.1 ∧
    0 < (logRow j).2.2.2 := by decide +kernel

variable {I : Type*} (s : Finset I) (p : I → ℝ)

/-- If the true-label probabilities and five directional enclosures match
the archive, *every* positive common blend away from context hurts log loss. -/
theorem log_optimum (q : Fin 5 → I → ℝ) (w : Fin 5 → ℝ)
    (hw : ∀ j, 0 ≤ w j) (mass : ∑ j, w j ≤ 1) (move : ∃ j, 0 < w j)
    (hp : ∀ i ∈ s, 0 < p i) (hq : ∀ j, ∀ i ∈ s, 0 < q j i)
    (data : ∀ j, (scale : ℝ) * slope s p q (fun i => (p i)⁻¹) j ≤ -((logRow j).1 : ℝ)) :
    ∑ i ∈ s, (Real.log (blend univ w p q i) - Real.log (p i)) < 0 := by
  refine lt_of_le_of_lt (log_bound s univ w p q (fun j _ => hw j) mass hp (fun j _ => hq j)) ?_
  have neg : ∀ j, slope s p q (fun i => (p i)⁻¹) j < 0 := by
    intro j
    have good : (0:ℝ) < (logRow j).1 := by exact_mod_cast (log_margins j).1
    have bad := lt_of_le_of_lt (data j) (neg_neg_of_pos good)
    exact neg_of_mul_neg_right bad (Nat.cast_nonneg scale)
  obtain ⟨k,hk⟩ := move
  have bound : ∑ j, w j * slope s p q (fun i => (p i)⁻¹) j < ∑ _j : Fin 5, (0:ℝ) :=
    sum_lt_sum (fun j _ => mul_nonpos_of_nonneg_of_nonpos (hw j) (neg j).le)
      ⟨k, mem_univ _, mul_neg_of_pos_of_neg hk (neg k)⟩
  simpa using bound

def moments (j : Fin 6) : ℤ × ℤ :=
  if h : j.val < 4 then
    let r := squareRow ⟨j.val,h⟩
    (-r.1, if r.2.1 = 1 then -(r.2.2.1:ℤ) else r.2.2.1)
  else if j.val = 4 then (a,b) else (0,0)

theorem square_margins : ∀ j : Fin 6, (b:ℤ) * (moments j).1 ≤ (a:ℤ) * (moments j).2 ∧
    (j.val < 4 → (b:ℤ) * (moments j).1 < (a:ℤ) * (moments j).2) := by decide +kernel

theorem tick_check : ∀ j : Fin 4, a * (squareRow j).2.2.1 + (squareRow j).2.2.2 =
    b * (squareRow j).1 ∧ (squareRow j).2.1 = 1 := by decide +kernel

noncomputable def r : ℝ := (a:ℝ) / b
noncomputable def κ : ℝ := (unit:ℝ)^2

theorem weight : 43258 / 100000 < r ∧ r < 43259 / 100000 := by norm_num [r,a,b]

/-- The reference is the context forecast p plus r times the displacement u
to history. Its squared error is minimal among mixtures of all six forecasts. -/
theorem brier_optimum (q : Fin 6 → I → ℝ) (w : Fin 6 → ℝ) (u : I → ℝ)
    (hw : ∀ j, 0 ≤ w j)
    (hh : κ * (∑ i ∈ s, (1-p i) * u i) = a)
    (h2 : κ * (∑ i ∈ s, u i ^ 2) = b)
    (hc : ∀ j, κ * (∑ i ∈ s, (1-p i) * (q j i-p i)) = (moments j).1)
    (hd : ∀ j, κ * (∑ i ∈ s, u i * (q j i-p i)) = (moments j).2) :
    let base := fun i => p i + r*u i
    ∑ i ∈ s, ((1 - base i)^2 - (1 - blend univ w base q i)^2) ≤ 0 := by
  intro base
  refine (brier_bound s univ w base q).trans ?_
  apply sum_nonpos
  intro j _
  apply mul_nonpos_of_nonneg_of_nonpos (hw j)
  have hb : 0 < (b:ℝ) := by norm_num [b]
  have hκ : 0 < κ := by norm_num [κ,unit]
  have ht := projection s p u (q j) r κ a b (moments j).1 (moments j).2 hh h2 (hc j) (hd j)
    (div_mul_cancel₀ _ hb.ne')
  apply nonpos_of_mul_nonpos_right _ hκ
  unfold slope base
  rw [ht]
  have hv : (b:ℝ) * (moments j).1 ≤ (a:ℝ) * (moments j).2 := by
    exact_mod_cast (square_margins j).1
  have hq : ((moments j).1:ℝ) ≤ r * (moments j).2 := by
    rw [r, div_mul_eq_mul_div, le_div_iff₀ hb, mul_comm]
    exact hv
  linarith

end Studies.WarningBlend
