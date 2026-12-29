import ResearchLab.Economics.AdvanceOrders
import Mathlib.Data.Fintype.BigOperators

/-! The reference terms in research/trade-stop/order_agents.py. Quantities on
each route share the same basic-price units. The production law and the data
remain inputs. The small two-buyer calculations below use unit installments. -/

namespace Studies.AdvanceOrders

open ResearchLab.AdvanceOrders

variable {S B X : Type}

/-- Eligible lost purchases are already split over incumbent routes, before
applying the replacement fraction. The previous output rate scales ordinary
final sales. A step lasts 15 days and qualification takes 30 days. -/
def reference (eligible : Routes S B) (sales : S → ℚ≥0) (initial : X)
    (rate : ℕ → X → S → ℚ≥0) (batch : ℕ → X → Routes S B → X) : Economy S B X where
  book s b := 4 / 5 * eligible s b
  initial := initial
  available t x s := if 15 * t < 30 then 0 else 1 / 10 * rate t x s * sales s
  update := batch

/-- With current priority, even different order histories give the same
production and deliveries. Each supplier withdraws exactly the smaller of
the available diversion and its original replacement book. -/
theorem reference_paths [Fintype S] [Fintype B] (eligible : Routes S B)
    (sales : S → ℚ≥0) (initial : X) (rate : ℕ → X → S → ℚ≥0)
    (batch : ℕ → X → Routes S B → X) (p q : Policy S B X) (t : ℕ) :
    let m := reference eligible sales initial rate batch
    deliveries m p t = deliveries m q t ∧
    (run m p t).production = (run m q t).production ∧
    (run m p t).credit = (fun _ => 0) ∧
    ∀ s, ∑ b, deliveries m p t s b =
      min (if 15 * t < 30 then 0 else 1 / 10 * rate t (run m p t).production s * sales s)
        (4 / 5 * ∑ b, eligible s b) := by
  intro m
  obtain ⟨shipments, _, output⟩ := policy_invariant m p q t
  obtain ⟨fixedOutput, zeroCredit⟩ := run_eq_fixed m p t
  refine ⟨shipments, output, zeroCredit, fun s => ?_⟩
  rw [withdrawals, fixedOutput, Finset.mul_sum]
  rfl

/-- One supplier, one installment for each of two buyers. Only the first
buyer (true) requests another installment ahead of time. -/
def due (_ : Bool) : ℚ≥0 := 1

def oneEarly (b : Bool) : ℚ≥0 := if b then 1 else 0

/-- One unaffected unit plus up to one replacement unit make a full batch. -/
def carRate (received : ℚ≥0) : ℚ≥0 := (1 + min 1 received) / 2

/-- Keep the book ceiling. Pooling the extra order with current claims
redistributes one scarce unit and changes both buyers' output rates. -/
theorem without_priority :
    let limit := min 1 (∑ b, due b)
    let fixedOrders := allocate limit due
    let pooled := allocate limit (fun b => due b + oneEarly b)
    fixedOrders true = 1 / 2 ∧ fixedOrders false = 1 / 2 ∧
    pooled true = 2 / 3 ∧ pooled false = 1 / 3 ∧
    carRate (fixedOrders true) = 3 / 4 ∧
    carRate (pooled true) = 5 / 6 ∧ carRate (pooled false) = 2 / 3 := by
  simp only [allocate, Fintype.sum_bool]
  decide +kernel

/-- Keep current priority. Without the book ceiling, half a spare unit
changes both today's shipments and tomorrow's advance credit. -/
theorem without_limit :
    let fixedOrders := clear (5 / 2) due (fun _ => 0)
    let advanced := clear (5 / 2) due oneEarly
    let credit := fun f => nextCredit (fun _ : Unit => due) (fun _ => 0) (fun _ => f)
    fixedOrders true = 1 ∧ fixedOrders false = 1 ∧
    advanced true = 3 / 2 ∧ advanced false = 1 ∧
    credit fixedOrders true = 0 ∧ credit advanced true = 1 / 2 ∧ credit advanced false = 0 := by
  simp only [nextCredit, clear, allocate, Fintype.sum_unique, Fintype.sum_bool]
  decide +kernel

end Studies.AdvanceOrders
