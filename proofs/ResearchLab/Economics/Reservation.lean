import ResearchLab.Economics.Relief
import Mathlib.Tactic.Linarith

/-! Capacity is chosen before the sender sees the outside option. The
cost of a commitment is paid if the supplier enters, even in peace.
Integer payoffs may be rescaled to price a finite distribution of states. -/

namespace ResearchLab.Reservation

open Relief

def value (w : Game) : ℤ :=
  if starts w then receiver w (supports w) else w.resolve

def persists (w : Game) : Bool := starts w && keeps w (supports w)

theorem relief (w : Game) (hr : 0 ≤ w.resolve) (hl : 0 ≤ w.avoidable)
    (h : changes w) : value w = -w.sunk ∧ persists w = false := by
  obtain ⟨hc, hv⟩ := realized w hr hl h
  simp [value,persists,h.1,hv,hc]

theorem deterred (w : Game) (h : starts w = false) :
    value w = w.resolve ∧ persists w = false := by
  simp [value,persists,h]

/-- At the receiver's cutoff, whether the dispute starts now depends
only on whether continuing is independently worthwhile for the sender. -/
theorem defended (w : Game) (hl : 0 ≤ w.avoidable) (hr : w.avoidable ≤ w.resolve) :
    supports w = true ∧ (starts w = true ↔ w.entry < max 0 w.keepBacked) := by
  have hs : supports w = true := by
    cases h : supports w with
    | false =>
      have he := (response w (by omega) hl).mp h
      omega
    | true => rfl
  exact ⟨hs, no_change w hs⟩

structure Plan where
  gap : ℤ
  gain : ℤ
  price : ℤ

variable (p : Plan)

/-- The investment needs this much firm compensation after accounting
for ordinary margins and any expected scarcity premium. -/
def needed : ℤ := max 0 p.gap

def builds (fee : ℤ) : Bool := decide (p.gap ≤ fee)

def supplier (fee : ℤ) (enter : Bool) : ℤ :=
  if enter then fee - p.gap else 0

def buyer (fee : ℤ) : ℤ :=
  if builds p fee then p.gain - p.price * fee else 0

/-- No voluntary payment if the gain just covers a positive fee. -/
def offerFee : ℤ :=
  if p.price * needed p < p.gain then needed p else 0

theorem supplier_best (fee : ℤ) (a : Bool) :
    supplier p fee a ≤ supplier p fee (builds p fee) := by
  cases a <;> simp only [supplier,builds,decide_eq_true_eq] <;> split_ifs <;> omega

theorem threshold (fee : ℤ) (hf : 0 ≤ fee) :
    builds p fee = true ↔ needed p ≤ fee := by
  simp only [builds,decide_eq_true_eq,needed]
  omega

theorem feasible : 0 ≤ offerFee p := by
  unfold offerFee needed
  split_ifs <;> omega

theorem buyer_best (hp : 0 ≤ p.price) (fee : ℤ) (hf : 0 ≤ fee) :
    buyer p fee ≤ buyer p (offerFee p) := by
  by_cases hn : p.gap ≤ 0
  · have hm := mul_nonneg hp hf
    simp [buyer,builds,offerFee,needed,hn,le_trans hn hf]
    omega
  · have he : needed p = p.gap := max_eq_right (by omega)
    by_cases hb : p.gap ≤ fee
    · have hm := mul_le_mul_of_nonneg_left hb hp
      simp only [buyer,offerFee,builds,decide_eq_true_eq,he]
      split_ifs <;> omega
    · simp only [buyer,offerFee,builds,decide_eq_true_eq,he]
      split_ifs <;> omega

theorem outcome : builds p (offerFee p) = true ↔
    p.gap ≤ 0 ∨ p.price * needed p < p.gain := by
  rw [threshold p _ (feasible p)]
  have hz : needed p ≤ 0 ↔ p.gap ≤ 0 := by unfold needed; omega
  unfold offerFee
  split_ifs <;> omega

/-- A stress state has weight 'hits' out of 'total'. Nothing changes
in the quiet state except the fee and the supplier's ordinary economics.
Both parties' net expected values are scaled by total. -/
def funding (base built : Game) (cost premium hits total price : ℤ) : Plan :=
  ⟨total * cost - (if persists built then hits * premium else 0),
    hits * (value built - value base), price⟩

/-- When the investment prevents the dispute, even a large scarcity
premium cannot support it. Positive ordinary shortfall requires a strictly
worthwhile guarantee for the buyer. -/
theorem prevention (base built : Game) (cost premium hits total price : ℤ)
    (hc : 0 < total * cost) (no : starts built = false) :
    let q := funding base built cost premium hits total price
    builds q (offerFee q) = true ↔
      price * (total * cost) < hits * (built.resolve - value base) := by
  dsimp only
  rw [outcome]
  obtain ⟨hv, hp⟩ := deterred _ no
  simp [needed, funding, hp, hv, max_eq_right hc.le, not_le.mpr hc]

end ResearchLab.Reservation
