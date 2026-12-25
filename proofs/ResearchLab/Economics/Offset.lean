import Mathlib.Algebra.Order.Field.Basic
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! A supplier loss, an offset by other origins, and how the choice of baseline
affects this joint comparison. All four input quantities must share one unit. -/
namespace ResearchLab.Offset

/-- First pair of quantities from one origin and other origins. Second pair
from the following year. The expected path multiplies both initial amounts. -/
structure Window where
  c : ℚ
  o : ℚ
  d : ℚ
  z : ℚ

variable (w : Window)

def loss (r : ℚ) := r * w.c - w.d
def gain (r : ℚ) := w.z - r * w.o
def deficit (r : ℚ) := r * (w.c+w.o) - (w.d+w.z)
def above (p r : ℚ) : Prop := p * loss w r ≤ gain w r
def boundary (p : ℚ) := (w.z + p*w.d)/(w.o + p*w.c)

theorem balance (r : ℚ) : deficit w r = loss w r - gain w r := by
  unfold deficit loss gain
  ring

/-- To interpret p as a share of lost units, require positive loss separately. -/
theorem threshold (p r : ℚ) (pos : 0 < w.o + p*w.c) :
    above w p r ↔ r ≤ boundary w p := by
  unfold above loss gain boundary
  rw [le_div_iff₀ pos]
  constructor <;> intro h <;> linarith only [h]

theorem interval (p a b : ℚ) (pos : 0 < w.o + p*w.c) (ord : a ≤ b) :
    (∀ r, a ≤ r → r ≤ b → above w p r) ↔ above w p b := by
  constructor
  · intro h; exact h b ord le_rfl
  · intro h r _ hr
    rw [threshold w _ _ pos] at *
    exact hr.trans h

theorem half_short (r : ℚ) :
    ¬above w (1/2) r ↔ loss w r < 2 * deficit w r := by
  unfold above
  rw [balance]
  constructor <;> intro h <;> linarith only [h]

/-- When a share of the surviving *outside* deliveries also fails, solving
for that share answers a different question from transport or policy intent. -/
theorem tolerance (p r q : ℚ) (pos : 0 < w.z) :
    above {w with z := (1-q)*w.z} p r ↔
      q ≤ (gain w r - p*loss w r)/w.z := by
  rw [le_div_iff₀ pos]
  unfold above gain loss
  dsimp only
  constructor <;> intro h <;> linarith only [h]

/-- Total quantity after the additional loss, in quarters of a unit. -/
theorem quarter (b c d z : ℤ) :
    (c-d) * 2 ≤ 3*z - 4*b ↔ 2*(2*b + (c-d)) ≤ 3*z := by omega

/-- When the new forecast is strictly higher, it improves absolute error if
and only if delivery beats the midpoint. No probability model is needed. -/
theorem midpoint (x y actual : ℚ) (more : x < y) :
    |actual-y| < |actual-x| ↔ x + y < 2 * actual := by
  by_cases h : 0 ≤ actual-y
  · rw [abs_of_nonneg h, abs_of_nonneg (by linarith : 0 ≤ actual-x)]
    constructor <;> intro <;> linarith
  · rw [abs_of_neg (lt_of_not_ge h)]
    by_cases k : 0 ≤ actual-x
    · rw [abs_of_nonneg k]
      constructor <;> intro <;> linarith
    · rw [abs_of_neg (lt_of_not_ge k)]
      constructor <;> intro <;> linarith

/-- Gains before the window can mask a missed order, as can later deliveries. -/
theorem persistence (gap early late : ℤ) :
    gap ≤ 2 * (gap - early - late) ↔ 2 * (early+late) ≤ gap := by omega

/-- An observation later found missing may be outside the screen, a positive
or a negative. Prove the exact threshold for a robust strict majority. -/
theorem robust (yes total missing : ℕ) :
    (∀ extra votes : ℕ, extra ≤ missing → votes ≤ extra → total+extra < 2*(yes+votes))
    ↔ total+missing < 2*yes := by
  constructor
  · intro h; have := h missing 0 le_rfl (Nat.zero_le _); omega
  · intro h e v he _; omega

theorem excluded (yes total missing : ℕ) :
    (∀ extra votes : ℕ, extra ≤ missing → votes ≤ extra → 2*(yes+votes) ≤ total+extra)
    ↔ 2*yes + missing ≤ total := by
  constructor
  · intro h; have := h missing missing le_rfl le_rfl; omega
  · intro h e v he hv; omega

end ResearchLab.Offset
