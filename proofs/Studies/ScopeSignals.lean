import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! Jiang and Rubinton, Table 5, in tenths of a percentage point.
A belief over three alternative single shocks. The simultaneous
shock is an independent model output, outside that simplex. -/
namespace Studies.ScopeSignals
noncomputable section

/-- Investment, adoption, top establishment gain and loss, top sales
gain and loss, and the decline in labor share. -/
def comparison : List (String × List Nat) := [
  ("price",[9,18,19,0,22,0,6]),
  ("fixed",[9,15,0,10,0,16,0]),
  ("bias",[9,3,13,0,23,0,3]),
  ("joint",[24,23,39,0,49,0,9]),
  ("spread",[15,16,222,10,54,10]),
  ("error",[43,90,163,180])]

def adopt (p f b : ℝ) := 18*p+15*f+3*b
def labor (p b : ℝ) := 6*p+3*b
def sales (p f b : ℝ) := 22*p-16*f+23*b
def belief (p f b : ℝ) : Prop := 0 ≤ p ∧ 0 ≤ f ∧ 0 ≤ b ∧ p+f+b = 1

theorem bounds {p f b : ℝ} (h : belief p f b) :
    let a := adopt p f b
    let y := sales p f b
    9*p+9*f+9*b = 9 ∧ (131-13*a)/4 ≤ y ∧ (38*a-618)/3 ≤ y ∧
      y ≤ (348-a)/15 := by
  obtain ⟨_,_,_,_⟩ := h
  simp only [adopt,sales]
  exact ⟨by linarith,by linarith,by linarith,by linarith⟩

theorem sharp (y : ℝ) :
    (∃ p f b, belief p f b ∧ adopt p f b = 15 ∧ sales p f b = y) ↔
      -16 ≤ y ∧ y ≤ 222/10 := by
  constructor
  · rintro ⟨p,f,b,h,t,rfl⟩
    have e := bounds h
    dsimp at e
    rw [t] at e
    exact ⟨by linarith [e.2.1],by linarith [e.2.2.2]⟩
  · rintro ⟨lo,hi⟩
    refine ⟨4*(y+16)/191,1-5*(y+16)/191,(y+16)/191,?_,?_,?_⟩
    · exact ⟨by linarith,by linarith,by linarith,by ring⟩
    · unfold adopt; ring
    · unfold sales; ring

theorem probability {p f b : ℝ} (h : belief p f b) (a : adopt p f b = 15) :
    5*sales p f b = -80+191*(p+b) ∧ 5*labor p b = 27*(p+b) ∧
    (0 < sales p f b ↔ 80/191 < p+b) := by
  unfold sales labor
  unfold adopt at a
  have e := h.2.2.2
  exact ⟨by linarith,by linarith,by constructor <;> intro <;> linarith⟩

theorem recover {p f b : ℝ} (h : belief p f b) :
    27*sales p f b = 168-40*adopt p f b+191*labor p b ∧
    27*p = adopt p f b + 4*labor p b-15 ∧
    3*b = labor p b - 6*p := by
  unfold sales adopt labor
  exact ⟨by linarith [h.2.2.2],by linarith [h.2.2.2],by ring⟩

/-- All three individual counterfactuals are in the plane. The
observed vector of the fourth one need not be in it. -/
theorem interaction :
    49-(22-16+23 : ℝ) = 20 ∧ 39-(19-10+13 : ℝ) = 17 ∧
    27*(49:ℝ) ≠ 168-40*23+191*9 := by norm_num

/-- If input columns can each be off by half a tenth, errors
in recovering the sales forecast can accumulate. -/
theorem sensitivity {y l a x da dl dy : ℝ}
    (ha : -1/2 ≤ da ∧ da ≤ 1/2) (hl : -1/2 ≤ dl ∧ dl ≤ 1/2)
    (hy : -1/2 ≤ dy ∧ dy ≤ 1/2)
    (model : 27*y = 168-40*a+191*l)
    (reading : 27*x = 168-40*(a+da)+191*(l+dl)) :
    -43/90 ≤ (x-(y+dy))/10 ∧ (x-(y+dy))/10 ≤ 43/90 := by
  obtain ⟨_,_⟩ := ha
  obtain ⟨_,_⟩ := hl
  obtain ⟨_,_⟩ := hy
  constructor <;> linarith

theorem rounded {y l a x da dl dy : ℝ}
    (ha : -1 ≤ da ∧ da ≤ 1) (hl : -1 ≤ dl ∧ dl ≤ 1)
    (hy : -1/2 ≤ dy ∧ dy ≤ 1/2)
    (model : 27*y = 168-40*a+191*l)
    (reading : 27*x = 168-40*(a+da)+191*(l+dl)) :
    -163/180 ≤ (x-(y+dy))/10 ∧ (x-(y+dy))/10 ≤ 163/180 := by
  obtain ⟨_,_⟩ := ha
  obtain ⟨_,_⟩ := hl
  obtain ⟨_,_⟩ := hy
  constructor <;> linarith

end
end Studies.ScopeSignals
