import ResearchLab.Ramp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! Static candidate screen. Distances in mil relative to L1, voltages as
magnitudes, currents A, frequency MHz, capacitance µF and inductance µH. -/
namespace Studies.Converter

open ResearchLab.Ramp
noncomputable section

/-- The via center must be outside the open 524 mil square. -/
def outside (x y : ℝ) : Prop := x ≤ -262 ∨ 262 ≤ x ∨ y ≤ -262 ∨ 262 ≤ y

def cost (x y : ℝ) : ℝ := (x-159)^2 + (y+199)^2

theorem shortest (x y : ℝ) (ok : outside x y) :
    63^2 ≤ cost x y ∧ (cost x y = 63^2 ↔ x = 159 ∧ y = -262) := by
  unfold cost
  have hx := sq_nonneg (x-159)
  have hy := sq_nonneg (y+199)
  constructor
  · rcases ok with h|h|h|h <;> nlinarith
  constructor
  · intro h
    rcases ok with a|a|a|a
    · nlinarith
    · nlinarith
    · constructor <;> nlinarith
    · nlinarith
  · rintro ⟨rfl,rfl⟩
    norm_num

/-- R2 + R3 and R4 in kΩ. Error covers the specified finite FB loading
scenario in volts, conditional on a closed loop and no tap current. -/
theorem divider (ref top bot err : ℝ)
    (hl : 784/1000 ≤ ref) (hh : ref ≤ 816/1000)
    (tl : 99/100 * 1430499/10000 ≤ top) (th : top ≤ 101/100 * 1430499/10000)
    (bl : 99/100 * 102/10 ≤ bot) (bh : bot ≤ 101/100 * 102/10)
    (el : -22/1000 ≤ err) (eh : err ≤ 22/1000) :
    57/5 ≤ ref * (1+top/bot) + err ∧ ref * (1+top/bot) + err ≤ 63/5 := by
  have bp : 0 < bot := by linarith
  have xp : 0 ≤ top := by linarith
  have l : (1374:ℝ)/100 ≤ top/bot := (le_div_iff₀ bp).mpr (by linarith)
  have h : top/bot ≤ (1431:ℝ)/100 := (div_le_iff₀ bp).mpr (by linarith)
  constructor
  · nlinarith [mul_le_mul hl l (by norm_num) (by linarith)]
  · nlinarith [mul_le_mul hh h (by positivity) (by norm_num)]

def slowest (fast : Bool) : ℝ := if fast then 94/100 else 423/1000

def fastest (fast : Bool) : ℝ := if fast then 1431/1000 else 583/1000

/-- Ideal frozen-cycle family. The 100 mV capacitive budget is separate
from the other 20 mV. Timing bounds are screening assumptions. -/
def Operating (fast small : Bool) (k : ℕ) : Prop :=
  ∀ u v i f l g m b t c : ℝ,
  8 ≤ u → u ≤ 16 → 57/5 ≤ v → v ≤ 63/5 → 2/5 ≤ i → i ≤ 6/5 →
  slowest fast ≤ f → f ≤ fastest fast →
  (if small then 136/25 else 48/5) ≤ l → l ≤ (if small then 204/25 else 72/5) →
  41/10*k ≤ c →
  (1-g)*u = g*v → g*m = i → 2*b*(l*f) = v → 0 ≤ t → t ≤ 1 →
  0 < m-b*g ∧ m-b*g < 29/10 ∧ m+b*g ≤ 18/5 ∧ u+v ≤ 30 ∧
  70/1000*f ≤ 1-g ∧ 140/1000*f ≤ g ∧
  charge (i*(1-g)) (b*g^2) t ≤ 1/10*f*c

theorem enough (k : ℕ) (hk : 2 ≤ k) : Operating true true k := by
  intro u v i f l g m b t c ul uh vl vh il ih fl fh ll lh cl bal avg ramp tl th
  norm_num [slowest,fastest] at fl fh ll lh
  have fp : 0 < f := by linarith
  have lf : 51/10 ≤ l*f := by linarith [mul_le_mul ll fl (by norm_num) (by linarith)]
  have hf : l*f ≤ 117/10 := by linarith [mul_le_mul lh fh fp.le (by norm_num)]
  have bp : 0 ≤ b := by
    apply le_of_mul_le_mul_right _ (by linarith : 0 < l*f)
    linarith
  have bh : b ≤ 5/4 := by nlinarith [mul_le_mul_of_nonneg_left lf bp]
  obtain ⟨gl,gh⟩ := fraction_bounds u v g (40/103) (80/137)
    (by linarith) bal (by linarith) (by linarith)
  have gp : 0 < g := by linarith
  have hp : 0 ≤ 1-g := by linarith
  have xh : b*g^2 ≤ 20/51 := by
    have a : v*g*g ≤ 4 := by
      rw [mul_comm v g, ← bal]
      nlinarith only [sq_nonneg (2*g-1),
        mul_le_mul_of_nonneg_right (mul_le_mul_of_nonneg_left uh hp) gp.le]
    have b1 := mul_le_mul_of_nonneg_left lf (show 0 ≤ b*g^2 by positivity)
    have a1 := congrArg (fun z => z*g*g) ramp
    linarith only [a,b1,a1]
  refine ⟨?_,?_,peak_limit _ _ _ _ _ _ _ _ _ gp gl gh (by norm_num) bh ih avg
    (by norm_num) (by norm_num),by linarith,by linarith,by linarith,?_⟩
  · apply pos_of_mul_pos_right _ gp.le
    nlinarith only [avg,il,xh]
  · have mean : m ≤ 309/100 := by
      apply le_of_mul_le_mul_left _ gp
      linarith
    have low : 47/10 ≤ v*g := by
      linarith [mul_le_mul_of_nonneg_right vl gp.le,mul_le_mul_of_nonneg_left ul hp]
    have a := congrArg (fun z => z*g) ramp
    linarith only [mean,low,a,mul_le_mul_of_nonneg_left hf (show 0 ≤ b*g by positivity)]
  · have hb : i*(1-g) ≤ 378/515 := by
      nlinarith [mul_le_mul ih (show 1-g ≤ 1-40/103 by linarith) (by linarith) (by norm_num)]
    have h := charge_bounds (i*(1-g)) (b*g^2) t (378/515) tl th
      (mul_nonneg (by linarith) (by linarith)) hb (by positivity) (by linarith)
    have hn : (2:ℝ) ≤ k := by exact_mod_cast hk
    have hc : 82/10 ≤ c := by linarith
    linarith [h.2,mul_le_mul fl hc (by norm_num) fp.le]

/-- A single actual corner of the ideal family rejects too few capacitors.
Use nominal inductance, so this corner stays in positive conduction. -/
theorem necessary (fast small : Bool) (k : ℕ) (h : Operating fast small k) :
    (378:ℝ)/515 ≤ 1/10 * slowest fast * (41/10*k) := by
  let l : ℝ := if small then 34/5 else 12
  have q := h 8 (63/5) (6/5) (slowest fast) l (40/103) (309/100)
    ((63/5)/(2*l*slowest fast)) 1 (41/10*k)
    (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)
    (by norm_num) le_rfl (by cases fast <;> norm_num [slowest,fastest])
    (by cases small <;> norm_num [l]) (by cases small <;> norm_num [l])
    le_rfl (by norm_num) (by norm_num)
    (by cases fast <;> cases small <;> norm_num [l,slowest]) (by norm_num) le_rfl
  have hh := q.2.2.2.2.2.2
  convert hh using 1
  norm_num [charge]

/-- The fast, 12 µH design fails the 2.9 A low-side screen at full load
even at nominal inductance. The stock of capacitors cannot change that. -/
theorem valley (k : ℕ) : ¬ Operating true false k := by
  intro h
  have q := h 8 (25/2) (6/5) (6/5) 12 (16/41) (123/40)
    ((25/2)/(24*(6/5))) 1 (41/10*k)
    (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num)
    (by norm_num) (by norm_num [slowest]) (by norm_num [fastest])
    (by norm_num) (by norm_num) le_rfl (by norm_num) (by norm_num)
    (by norm_num) (by norm_num) le_rfl
  have bad := q.2.1
  norm_num at bad

def Screen (rev fast small : Bool) (k : ℕ) (x y : ℝ) : Prop :=
  let r : ℝ := if rev then 143 else 536/10
  57/5 ≤ 8/10 * (1+(r+499/10000)/(102/10)) ∧
  k ≤ 3 ∧ outside x y ∧ Operating fast small k

theorem optimal :
    Screen true true true 2 159 (-262) ∧
    ∀ rev fast small k x y, Screen rev fast small k x y →
      rev = true ∧ fast = true ∧ small = true ∧ 2 ≤ k ∧ 63^2 ≤ cost x y := by
  refine ⟨⟨by norm_num,by decide,Or.inr (Or.inr (Or.inl le_rfl)), enough 2 le_rfl⟩,?_⟩
  intro rev fast small k x y h
  obtain ⟨hr,hk,hg,ho⟩ := h
  have cap := necessary fast small k ho
  have hk' : (k:ℝ) ≤ 3 := by exact_mod_cast hk
  have hf : fast = true := by
    cases fast
    · norm_num [slowest] at cap
      linarith
    · rfl
  subst fast
  refine ⟨?_,rfl,?_,?_,(shortest x y hg).1⟩
  · cases rev <;> norm_num at *
  · cases small
    · exact (valley k ho).elim
    · rfl
  · by_contra! ha
    have h1 : k ≤ 1 := by omega
    have h1' : (k:ℝ) ≤ 1 := by exact_mod_cast h1
    norm_num [slowest] at cap
    linarith

end
end Studies.Converter
