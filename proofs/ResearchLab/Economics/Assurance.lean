import ResearchLab.Economics.Reproduction
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.LinearCombination

/-! Can two regions make the first exchange without putting at risk the
terminal stock each can obtain alone? These are physical continuation
guarantees. No probability or utility comparison enters the result. -/

namespace ResearchLab.Assurance

/-- Local accounting weights. One attempt can produce a of M or b of H.
Goods put in transit leave the balance at source. A delivered unit counts
at the weights of its recipient. -/
noncomputable def pair (p m h : ℝ) := p*m + (1-p)*h

theorem account {a b p s z m h x y m' h' outM outH inM inH : ℝ}
    (price : 0 ≤ p) (host : p ≤ 1) (hz : 0 ≤ z)
    (margM : p*a = z) (margH : (1-p)*b = z)
    (capM : x+y ≤ m) (capH : x+y ≤ h)
    (nextM : m'+outM ≤ s*m + a*x + inM) (nextH : h'+outH ≤ s*h + b*y + inH) :
    pair p m' h' + pair p outM outH ≤ (s+z)*pair p m h + pair p inM inH := by
  have cap : x+y ≤ pair p m h := by
    unfold pair
    linarith only [mul_le_mul_of_nonneg_left capM price,
      mul_le_mul_of_nonneg_left capH (sub_nonneg.mpr host)]
  have combined := mul_le_mul_of_nonneg_left cap hz
  unfold pair at *
  linarith only [combined,mul_le_mul_of_nonneg_left nextM price,
    mul_le_mul_of_nonneg_left nextH (sub_nonneg.mpr host),
    congrArg (· * x) margM,congrArg (· * y) margH]

/-- All possible separate autarky continuations from a first departure.
G is the domestic gross factor, D = G^lag until landing and R is the
residual domestic factor after landing. k caps the pre-departure balance.
The chosen cutoff occurs just after both departure decisions. -/
def fallback (G D R k outgoing assured : ℝ) : Prop :=
  ∃ after landing final : ℝ,
    after + outgoing ≤ G*k ∧
    landing ≤ D*after + assured ∧
    final ≤ R*landing ∧
    R*(D*(G*k)) ≤ final

theorem cover {G D R k outgoing assured : ℝ}
    (hp : 0 < R) (hd : 0 ≤ D) (safe : fallback G D R k outgoing assured) :
    D*outgoing ≤ assured := by
  obtain ⟨after,landing,final,cost,receive,tail,floor⟩ := safe
  have enough := le_of_mul_le_mul_left (floor.trans tail) hp
  linarith only [receive,enough,mul_le_mul_of_nonneg_left cost hd]

/-- A nonzero first move is possible in these two accounting inequalities
exactly when the product clears the bar. A and B are upper conversion ratios,
which include the retained fraction in transit. -/
theorem first_iff {A B D : ℝ} (ha : 0 ≤ A) (hb : 0 ≤ B) (hd : 0 < D) :
    (∃ x y : ℝ, 0 ≤ x ∧ 0 ≤ y ∧ 0 < x+y ∧ D*x ≤ A*y ∧ D*y ≤ B*x) ↔ D^2 ≤ A*B := by
  constructor
  · rintro ⟨x,y,hx,_,move,fx,fy⟩
    have xp : 0 < x := by
      by_contra! no
      have xe := le_antisymm no hx
      have yp : 0 < y := by linarith
      rw [xe,mul_zero] at fy
      exact (mul_pos hd yp).not_ge fy
    apply le_of_mul_le_mul_right _ xp
    linarith only [mul_le_mul_of_nonneg_left fx hd.le,mul_le_mul_of_nonneg_left fy ha]
  · intro cut
    exact ⟨D,B,hd.le,hb,by linarith,by linarith,by rw [mul_comm]⟩

/-- A uniform gate blocks every opening, even if its date is chosen adaptively. -/
theorem frozen {A B D : ℝ} (ha : 0 ≤ A) (hb : 0 ≤ B) (hd : 0 < D) (block : A*B < D^2)
    (x y : ℕ → ℝ) (capacity : ∀ n, 0 ≤ x n ∧ 0 ≤ y n)
    (first : ∀ n, (∀ i < n, x i = 0 ∧ y i = 0) → D*x n ≤ A*y n ∧ D*y n ≤ B*x n)
    (n : ℕ) : x n = 0 ∧ y n = 0 := by
  induction n using Nat.strong_induction_on with
  | h n ih =>
    obtain ⟨hx,hy⟩ := capacity n
    have no : ¬ 0 < x n + y n := by
      intro move
      exact block.not_ge ((first_iff ha hb hd).mp ⟨x n,y n,hx,hy,move,first n ih⟩)
    constructor <;> linarith

/-- If initial stock or risk tolerance supplies slack, quantify the largest
possible first payment below the threshold. -/
theorem buffer {A B D a b x y : ℝ} (ha : 0 ≤ A) (hd : 0 ≤ D)
    (block : A*B < D^2) (fx : D*x ≤ a+A*y) (fy : D*y ≤ b+B*x) :
    x ≤ (D*a + A*b)/(D^2 - A*B) := by
  rw [le_div_iff₀ (sub_pos.mpr block)]
  linarith only [mul_le_mul_of_nonneg_left fx hd,mul_le_mul_of_nonneg_left fy ha]

/-- Sufficient test for rebalancing a pair after any signed net trade at
one date. Both inequalities are physical, including production capacity. -/
def rebuild (a b s k m h result : ℝ) : Prop :=
  ∃ x y : ℝ, 0 ≤ x ∧ 0 ≤ y ∧ x+y = k ∧
    result = s*k + a*x + m ∧ result = s*k + b*y + h

theorem rebuildable {a b p s z k m h : ℝ} (ha : 0 < a) (hb : 0 < b)
    (margM : p*a = z) (margH : (1-p)*b = z)
    (capM : m-h ≤ b*k) (capH : h-m ≤ a*k) :
    rebuild a b s k m h ((s+z)*k + pair p m h) := by
  have hp : 0 < a+b := add_pos ha hb
  refine ⟨(b*k+h-m)/(a+b),(a*k+m-h)/(a+b),
    div_nonneg (by linarith) hp.le,div_nonneg (by linarith) hp.le,?_,?_,?_⟩
  · field_simp
    ring
  · unfold pair
    field_simp
    linear_combination (m-h-b*k) * margM + (h-m-a*k) * margH
  · unfold pair
    field_simp
    linear_combination (m-h-b*k) * margM + (h-m-a*k) * margH

/-- When conversion ratios suffice, two positive first shipments can be
made small enough to meet any two strictly positive size limits. The
amounts are in physical units before delivery loss. -/
theorem sized {a b c d D m h : ℝ} (ha : 0 < a)
    (hc : 0 ≤ c) (hd : 0 < d) (hp : 0 < D) (hm : 0 < m) (hh : 0 < h)
    (ratio : D^2*a*d ≤ b*c) :
    ∃ x y : ℝ, 0 < x ∧ 0 < y ∧ x ≤ m ∧ y ≤ h ∧ D*(a*x) ≤ b*y ∧ D*(d*y) ≤ c*x := by
  have cp : 0 < c := lt_of_le_of_ne hc (by
    intro e
    rw [← e,mul_zero] at ratio
    exact (by positivity : 0 < D^2*a*d).not_ge ratio)
  let r := c/(D*d)
  have hr : 0 < r := by unfold r; positivity
  have eq : D*d*r = c := by unfold r; field_simp
  have br : D*a ≤ b*r := by
    apply le_of_mul_le_mul_left _ (mul_pos hp hd)
    linarith only [ratio,congrArg (b * ·) eq]
  let x := min m (h/r)
  have hx : 0 < x := lt_min hm (by positivity)
  refine ⟨x,r*x,hx,mul_pos hr hx,min_le_left _ _,?_,?_,?_⟩
  · rw [mul_comm,← le_div_iff₀ hr]
    exact min_le_right _ _
  · linarith only [mul_le_mul_of_nonneg_right br hx.le]
  · linarith only [congrArg (· * x) eq]

/-- Arbitrary paired producers with the same domestic gross rate G.
F sends x physical M, U sends y physical H. At landing, inbound quantities
are i*y and j*x. They can re-balance into paired stock after any of the
promised fractions or better. D = L*G, with L the intervening domestic
multiplier. No upper bound on the positive lag is assumed. -/
theorem launch {a b c d s z v w f u L p q : ℝ}
    (ha : 0 < a) (hb : 0 < b) (hc : 0 < c) (hd : 0 < d)
    (hv : 0 < v) (hv1 : v < 1) (hw : 0 < w) (hw1 : w < 1)
    (fm : v*a = z) (fh : (1-v)*b = z) (um : w*c = z) (uh : (1-w)*d = z)
    (hg : 0 < s+z) (hf : 0 < f) (hu : 0 < u) (hl : 0 < L)
    (hp : 0 ≤ p) (hq : 0 ≤ q)
    (gate : ((s+z)*L)^2*v*(1-w) ≤ ((1-v)*p)*(w*q)) :
    ∃ x y : ℝ, 0 < x ∧ 0 < y ∧
      let F := (s+z)*f - v*x
      let U := (s+z)*u - (1-w)*y
      0 < F ∧ 0 < U ∧ rebuild a b s f (-x) 0 F ∧ rebuild c d s u 0 (-y) U ∧
      ∀ i j : ℝ, p ≤ i → i ≤ 1 → q ≤ j → j ≤ 1 →
        let A := (s+z)*(L*F) + (1-v)*(i*y)
        let B := (s+z)*(L*U) + w*(j*x)
        rebuild a b s (L*F) 0 (i*y) A ∧ rebuild c d s (L*U) (j*x) 0 B ∧
        (s+z)*L*((s+z)*f) ≤ A ∧ (s+z)*L*((s+z)*u) ≤ B ∧
        (p < i → (s+z)*L*((s+z)*f) < A) ∧ (q < j → (s+z)*L*((s+z)*u) < B) := by
  let X := min (a*f) (min ((s+z)*f/2) (d*(L*((s+z)*u/2))))
  let Y := min (d*u) (min ((s+z)*u/2) (a*(L*((s+z)*f/2))))
  have vp := sub_pos.mpr hv1
  have wp := sub_pos.mpr hw1
  have xp : 0 < X := by unfold X; exact lt_min (by positivity) (lt_min (by positivity) (by positivity))
  have yp : 0 < Y := by unfold Y; exact lt_min (by positivity) (lt_min (by positivity) (by positivity))
  obtain ⟨x,y,hx,hy,m,h,xok,yok⟩ := sized hv (mul_nonneg hw.le hq) wp (mul_pos hg hl) xp yp gate
  simp only [X,Y,le_min_iff] at m h
  have fbound : (s+z)*f/2 ≤ (s+z)*f-v*x := by
    linarith only [m.2.1,mul_lt_mul_of_pos_right hv1 hx]
  have ubound : (s+z)*u/2 ≤ (s+z)*u-(1-w)*y := by
    linarith only [h.2.1,mul_pos hw hy]
  have fpos := lt_of_lt_of_le (by positivity) fbound
  have upos := lt_of_lt_of_le (by positivity) ubound
  refine ⟨x,y,hx,hy,fpos,upos,?_,?_,?_⟩
  · convert rebuildable (s:=s) (k:=f) (m:=-x) (h:=0) ha hb fm fh
      (by linarith [mul_pos hb hf]) (by linarith only [m.1]) using 1
    unfold pair
    ring
  · convert rebuildable (s:=s) (k:=u) (m:=0) (h:=-y) hc hd um uh
      (by linarith only [h.1]) (by linarith [mul_pos hc hu]) using 1
    unfold pair
    ring
  · intro i j hi hi1 hj hj1
    dsimp only
    have ix := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_right hi hy.le) vp.le
    have jy := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_right hj hx.le) hw.le
    refine ⟨?_,?_,by linarith only [xok,ix],by linarith only [yok,jy],?_,?_⟩
    · have fit := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_left fbound hl.le) ha.le
      convert rebuildable (s:=s) (k:=L*((s+z)*f-v*x)) (m:=0) (h:=i*y) ha hb fm fh
        (by linarith only [mul_pos hb (mul_pos hl fpos),mul_nonneg (hp.trans hi) hy.le])
        (by linarith only [fit,h.2.2,mul_le_mul_of_nonneg_right hi1 hy.le]) using 1
      unfold pair
      ring
    · have fit := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_left ubound hl.le) hd.le
      convert rebuildable (s:=s) (k:=L*((s+z)*u-(1-w)*y)) (m:=j*x) (h:=0) hc hd um uh
        (by linarith only [fit,m.2.2,mul_le_mul_of_nonneg_right hj1 hx.le])
        (by linarith only [mul_pos hc (mul_pos hl upos),mul_nonneg (hq.trans hj) hx.le]) using 1
      unfold pair
      ring
    · intro more
      linarith only [xok,mul_lt_mul_of_pos_left (mul_lt_mul_of_pos_right more hy) vp]
    · intro more
      linarith only [yok,mul_lt_mul_of_pos_left (mul_lt_mul_of_pos_right more hx) hw]

end ResearchLab.Assurance
