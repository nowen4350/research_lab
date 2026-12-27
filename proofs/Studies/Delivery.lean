import ResearchLab.Economics.Assurance
import Mathlib.Tactic.NormNum

/-! Delayed shipment. p and q denote guaranteed fractions still reaching F
and U on a cutoff. Neither is a probability. A turn is one-tenth of the
reference production time. Deliveries normally arrive in full. -/
namespace Studies.Delivery
open ResearchLab.Assurance

theorem outward {m h : ℝ} (hm : 0 ≤ m) (hh : 0 ≤ h) :
    pair (3/5) m h ≤ 3*pair (1/5) m h ∧ pair (1/5) m h ≤ 2*pair (3/5) m h := by
  unfold pair
  constructor <;> linarith

/-- If an exit immediately following the first shipment leaves each side
its autarkic output, the two shipment costs x and y must pass this gate. -/
theorem gate {p q D R f z x y : ℝ} (hp : 0 ≤ p) (hq : 0 ≤ q)
    (hd : 0 < D) (hr : 0 < R) (hx : 0 ≤ x) (hy : 0 ≤ y) (move : 0 < x+y)
    (fSafe : fallback (51/50) D R f x (2*p*y))
    (uSafe : fallback (51/50) D R z y (3*q*x)) :
    D^2 ≤ 6*p*q := by
  have ok := (first_iff (by positivity : 0 ≤ 2*p) (by positivity : 0 ≤ 3*q) hd).mp
    ⟨x,y,hx,hy,move,cover hr hd.le fSafe,cover hr hd.le uSafe⟩
  linarith

theorem threshold :
    6*(41/100)^2 < (51/50 : ℝ)^2 ∧ (51/50 : ℝ)^2 < 6*(42/100)^2 ∧
    6*(42/100)^2 < (51/50 : ℝ)^4 ∧ (51/50 : ℝ)^4 < 6*(43/100)^2 ∧
    (51/50 : ℝ)^2 = 6*(867/5000) := by norm_num

theorem factory {k m h : ℝ} (c1 : m-h ≤ 3/20*k) (c2 : h-m ≤ 3/5*k) :
    rebuild (3/5) (3/20) (9/10) k m h (51/50*k + pair (1/5) m h) := by
  convert rebuildable (s := 9/10) (p := (1:ℝ)/5) (z := 3/25)
    (by norm_num : (0:ℝ) < 3/5) (by norm_num : (0:ℝ) < 3/20)
    (by norm_num) (by norm_num) c1 c2 using 1
  norm_num

theorem compute {k m h : ℝ} (c1 : m-h ≤ 3/10*k) (c2 : h-m ≤ 1/5*k) :
    rebuild (1/5) (3/10) (9/10) k m h (51/50*k + pair (3/5) m h) := by
  convert rebuildable (s := 9/10) (p := (3:ℝ)/5) (z := 3/25)
    (by norm_num : (0:ℝ) < 1/5) (by norm_num : (0:ℝ) < 3/10)
    (by norm_num) (by norm_num) c1 c2 using 1
  norm_num

/-- A constructive opening. Ship 1/10 of M and a matched h of H. Following
that, both sides can invest domestically while the cargo is in transit. At
landing they can rebalance for any delivery fractions at least as good as
promised. L is the gross domestic factor over the intervening idle-trade
rounds, so D = L*51/50. The guarantee holds also at equality. -/
theorem opening {p q D L : ℝ} (hp : 0 ≤ p) (hp1 : p ≤ 1)
    (hq : 0 ≤ q) (hq1 : q ≤ 1) (hl : 1 ≤ L) (scale : D = 51/50*L)
    (clears : D^2 ≤ 6*p*q) :
    ∃ h : ℝ, 0 < h ∧
      rebuild (3/5) (3/20) (9/10) 1 (-1/10) 0 1 ∧
      rebuild (1/5) (3/10) (9/10) 2 0 (-h) (51/25 - 2/5*h) ∧
      ∀ a b : ℝ, p ≤ a → a ≤ 1 → q ≤ b → b ≤ 1 →
        let k := L * (51/25 - 2/5*h)
        let outF := D + 4/5*(a*h)
        let outU := 51/50*k + 3/5*(b/10)
        rebuild (3/5) (3/20) (9/10) L 0 (a*h) outF ∧
        rebuild (1/5) (3/10) (9/10) k (b/10) 0 outU ∧
        51/50*D ≤ outF ∧ 51/25*D ≤ outU ∧
        (p < a → 51/50*D < outF) ∧ (q < b → 51/25*D < outU) := by
  have hd : 1 ≤ D := by linarith
  have pos : 0 < D := by linarith
  have qp : 0 < q := by nlinarith [mul_le_mul_of_nonneg_right hp1 hq]
  let h := 3*q/(20*D)
  have h0 : 0 < h := by unfold h; positivity
  have pp : D*h = 3*q/20 := by unfold h; field_simp
  have h1 : h ≤ 3/20 := by nlinarith
  have base : D/50 ≤ 4/5*(p*h) := by
    apply le_of_mul_le_mul_left _ pos
    linarith only [clears,congrArg (p * ·) pp]
  refine ⟨h,h0,?_,?_,?_⟩
  · convert factory (k:=1) (m:=-1/10) (h:=0) (by norm_num) (by norm_num) using 1
    norm_num [pair]
  · convert compute (k:=2) (m:=0) (h:=-h) (by linarith) (by linarith) using 1
    unfold pair
    ring
  · intro a b ha ha1 hb hb1
    dsimp only
    have inbound := mul_le_mul_of_nonneg_right ha h0.le
    have left := mul_nonneg hp h0.le
    have ah := mul_le_mul_of_nonneg_right ha1 h0.le
    have kmin : 1 ≤ L*(51/25 - 2/5*h) := by
      nlinarith [mul_le_mul_of_nonneg_right hl (show 0 ≤ 51/25-2/5*h by linarith)]
    have unpaid : 51/50*(L*(51/25-2/5*h)) = 51/25*D - 3/50*q := by
      linear_combination (-51/25+2/5*h) * scale - 2/5 * pp
    refine ⟨?_,?_,by linarith,by linarith,?_,?_⟩
    · convert factory (k:=L) (m:=0) (h:=a*h) (by linarith) (by linarith) using 1
      unfold pair
      linarith
    · convert compute (k:=L*(51/25-2/5*h)) (m:=b/10) (h:=0)
        (by linarith) (by linarith) using 1
      unfold pair
      ring
    · intro strict
      linarith only [base,mul_lt_mul_of_pos_right strict h0]
    · intro strict
      linarith only [unpaid,strict]

end Studies.Delivery
