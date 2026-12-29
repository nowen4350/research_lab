import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.Order.Field.Rat
import Mathlib.Algebra.Order.GroupWithZero.Basic
import Mathlib.Algebra.Order.Ring.NNRat
import Mathlib.Algebra.Order.Sub.Basic

/-! Replacement orders on a finite network. Quantities are nonnegative rationals.
Subtraction truncates at zero and division by zero gives zero, so an empty
book ships nothing and an inactive buyer has zero fill. -/

namespace ResearchLab.AdvanceOrders

variable {S B X : Type} [Fintype B]

/-- The capped fill rate equals the fraction of the book that can ship,
including when both expressions divide by zero. -/
theorem fill_rate (capacity total : ℚ≥0) :
    min 1 (capacity / total) = min capacity total / total := by
  by_cases h : total = 0
  · simp [h]
  have pos : 0 < total := pos_iff_ne_zero.mpr h
  rcases le_total capacity total with le | le
  · rw [min_eq_right ((div_le_one₀ pos).mpr le), min_eq_left le]
  · rw [min_eq_left ((one_le_div₀ pos).mpr le), min_eq_right le, div_self h]

/-- One supplier applies a common fill rate to all simultaneous claims. -/
def allocate (capacity : ℚ≥0) (claims : B → ℚ≥0) (b : B) : ℚ≥0 :=
  claims b * min 1 (capacity / ∑ i, claims i)

theorem sum_allocate (capacity : ℚ≥0) (claims : B → ℚ≥0) :
    ∑ b, allocate capacity claims b = min capacity (∑ b, claims b) := by
  simp only [allocate, fill_rate]
  rw [← Finset.sum_mul]
  by_cases h : ∑ b, claims b = 0
  · rw [h, zero_mul, min_eq_right (show 0 ≤ capacity from bot_le)]
  exact mul_div_cancel₀ _ h

theorem allocate_le (capacity : ℚ≥0) (claims : B → ℚ≥0) (b : B) :
    allocate capacity claims b ≤ claims b :=
  mul_le_of_le_one_right bot_le (min_le_left _ _)

/-- Only the remainder after actual current deliveries is available for advances. -/
def clear (capacity : ℚ≥0) (due early : B → ℚ≥0) (b : B) : ℚ≥0 :=
  let current := allocate capacity due
  current b + allocate (capacity - ∑ i, current i) early b

theorem clear_of_le (capacity : ℚ≥0) (due early : B → ℚ≥0)
    (h : capacity ≤ ∑ i, due i) :
    clear capacity due early = allocate capacity due := by
  funext b
  unfold clear
  dsimp only
  rw [sum_allocate, min_eq_left h, tsub_self]
  simp [allocate]

/-- The boundary is sharp at each supplier. With any positive volume of
advances, even a small surplus over current orders changes deliveries. -/
theorem clear_eq_iff (capacity : ℚ≥0) (due early : B → ℚ≥0) (h : 0 < ∑ i, early i) :
    clear capacity due early = allocate capacity due ↔ capacity ≤ ∑ i, due i := by
  refine ⟨fun heq => ?_, clear_of_le capacity due early⟩
  by_contra hle
  have extra := lt_min (tsub_pos_of_lt (lt_of_not_ge hle)) h
  have total := congrArg (fun f : B → ℚ≥0 => ∑ b, f b) heq
  simp only [clear, Finset.sum_add_distrib, sum_allocate, min_eq_right (le_of_not_ge hle)] at total
  exact (ne_of_gt (lt_add_of_pos_right _ extra)) total

/-- Rows are suppliers, columns are buyer-input pairs. Each entry is the
standing quantity for one installment on that route. -/
abbrev Routes (S B : Type) := S → B → ℚ≥0

/-- The fixed schedule has no advance orders or credit ledger. -/
def scheduled (book : Routes S B) (available : S → ℚ≥0) (s : S) : B → ℚ≥0 :=
  allocate (available s) (book s)

/-- A buyer nets its credit in installment units against the current claim
on every route. The supplier limit uses the full standing book before netting.
Early orders can be arbitrary quantities on each route. -/
def ship (book : Routes S B) (available : S → ℚ≥0) (credit : B → ℚ≥0)
    (early : Routes S B) (s : S) : B → ℚ≥0 :=
  clear (min (available s) (∑ b, book s b))
    (fun b => book s b * (1 - credit b)) (early s)

theorem ship_zero (book : Routes S B) (available : S → ℚ≥0) (early : Routes S B) :
    ship book available (fun _ => 0) early = scheduled book available := by
  funext s
  simp only [ship, tsub_zero, mul_one, scheduled]
  rw [clear_of_le _ _ _ (min_le_right _ _)]
  funext b
  simp only [allocate, fill_rate, min_eq_left (min_le_right (available s) (∑ i, book s i))]

variable [Fintype S]

/-- Credit is distinct from stock. Count all receipts across suppliers,
deduct one installment and let unfilled current orders expire. -/
def nextCredit (book : Routes S B) (credit : B → ℚ≥0) (sent : Routes S B) (b : B) : ℚ≥0 :=
  credit b + (∑ s, sent s b) / (∑ s, book s b) - 1

theorem credit_zero (book : Routes S B) (available : S → ℚ≥0) :
    nextCredit book (fun _ => 0) (scheduled book available) = (fun _ => 0) := by
  funext b
  unfold nextCredit
  rw [zero_add]
  apply tsub_eq_zero_of_le
  rcases eq_or_lt_of_le (show 0 ≤ ∑ s, book s b from bot_le) with h | h
  · rw [← h, div_zero]
    exact zero_le_one
  exact (div_le_one₀ h).mpr (Finset.sum_le_sum fun s _ => allocate_le _ _ _)

/-- X holds the real state, including stocks, output and any history of actual
deliveries needed for future capacity. The date can index arbitrary common
shocks. The same functions and initial state apply to both policies. Neither
function sees bids, private signals or missed advances. -/
structure Economy (S B X : Type) where
  book : Routes S B
  initial : X
  available : ℕ → X → S → ℚ≥0
  update : ℕ → X → Routes S B → X

/-- The order history records early requests and deliveries, newest first.
Policies may use it even though the physical transition cannot read it. -/
structure State (S B X : Type) where
  production : X
  credit : B → ℚ≥0
  history : List (Routes S B × Routes S B)

abbrev Policy (S B X : Type) := ℕ → State S B X → Routes S B

variable (m : Economy S B X)

/-- Real production on the fixed schedule, using available capacity directly. -/
def fixed : ℕ → X
  | 0 => m.initial
  | t + 1 =>
    let x := fixed t
    m.update t x (scheduled m.book (m.available t x))

/-- Opening state of round t. The initial advance balance is zero. -/
def run (p : Policy S B X) : ℕ → State S B X
  | 0 => ⟨m.initial, fun _ => 0, []⟩
  | t + 1 =>
    let st := run p t
    let early := p t st
    let sent := ship m.book (m.available t st.production) st.credit early
    ⟨m.update t st.production sent, nextCredit m.book st.credit sent,
      (early, sent) :: st.history⟩

def deliveries (p : Policy S B X) (t : ℕ) : Routes S B :=
  let st := run m p t
  ship m.book (m.available t st.production) st.credit (p t st)

theorem run_eq_fixed (p : Policy S B X) (t : ℕ) :
    (run m p t).production = fixed m t ∧ (run m p t).credit = (fun _ => 0) := by
  induction t with
  | zero => exact ⟨rfl, rfl⟩
  | succ t ih =>
    simp only [run, fixed, ih.1, ih.2, ship_zero, credit_zero, and_self]

theorem deliveries_eq_fixed (p : Policy S B X) (t : ℕ) :
    deliveries m p t = scheduled m.book (m.available t (fixed m t)) := by
  obtain ⟨hx, hc⟩ := run_eq_fixed m p t
  simp only [deliveries, hx, hc, ship_zero]

/-- Supplier withdrawals equal the limit in every round, including a shutdown. -/
theorem withdrawals (p : Policy S B X) (t : ℕ) (s : S) :
    ∑ b, deliveries m p t s b = min (m.available t (fixed m t) s) (∑ b, m.book s b) := by
  rw [deliveries_eq_fixed]
  exact sum_allocate _ _

/-- At every date, two arbitrary history-dependent policies agree on all
real deliveries, advance credits and production. Their bids can differ. -/
theorem policy_invariant (p q : Policy S B X) (t : ℕ) :
    deliveries m p t = deliveries m q t ∧
    (run m p t).credit = (run m q t).credit ∧
    (run m p t).production = (run m q t).production := by
  obtain ⟨xp, cp⟩ := run_eq_fixed m p t
  obtain ⟨xq, cq⟩ := run_eq_fixed m q t
  exact ⟨(deliveries_eq_fixed m p t).trans (deliveries_eq_fixed m q t).symm,
    cp.trans cq.symm, xp.trans xq.symm⟩

end ResearchLab.AdvanceOrders
