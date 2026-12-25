import ResearchLab.Economics.Rationing

/-! Same-year final-order equivalents, normalized to the same strictly positive base.
    The integer bounds are parts per billion, rounded outwards. -/

namespace Studies.TradeSpread
open ResearchLab.Rationing

variable {I J : Type*}

def flexible : Nat × Nat := (989960120, 989960121)
def limited : Nat × Nat := (889113865, 889113866)
def further : Nat × Nat := (752297012, 752297013)

/-- Feasibility, nonnegative row prices, and the two numerical comparisons are
    hypotheses about the input file, checked in certificates.py. -/
def Checked (p : Plan I J) (base : ℝ) (b : Nat × Nat) : Prop :=
  ∃ x y, Fits p x ∧ (∀ i ∈ p.rows, 0 ≤ y i) ∧
    b.1 * base ≤ 1000000000 * served p x ∧
    1000000000 * upper p y ≤ b.2 * base

theorem separates (p q : Plan I J) (base : ℝ) (pos : 0 < base)
    (lax : Checked p base flexible) (tight : Checked q base limited) :
    ∃ x, Fits p x ∧ ∀ z, Fits q z → 10 * (served p x - served q z) > base := by
  obtain ⟨x,_,hx,_,lo,_⟩ := lax
  obtain ⟨_,y,_,hy,_,hi⟩ := tight
  refine ⟨x, hx, ?_⟩
  intro z hz
  norm_num [flexible, limited] at lo hi
  linarith only [pos, lo, hi, ceiling q hz hy]

theorem outside (p q : Plan I J) (base : ℝ) (pos : 0 < base)
    (direct : Checked p base limited) (spill : Checked q base further) :
    ∃ x, Fits p x ∧ ∀ z, Fits q z → 100 * (served p x - served q z) > 13 * base := by
  obtain ⟨x,_,hx,_,lo,_⟩ := direct
  obtain ⟨_,y,_,hy,_,hi⟩ := spill
  refine ⟨x, hx, ?_⟩
  intro z hz
  norm_num [limited, further] at lo hi
  linarith only [pos, lo, hi, ceiling q hz hy]

end Studies.TradeSpread
