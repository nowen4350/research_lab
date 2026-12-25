import Std.Tactic

/-! On-time fulfillment with freely carried inventory and no substitution across dates
for missed orders. Orders and deliveries are nonnegative integers in identical units. -/

namespace ResearchLab.Replacement

structure Period where
  due : Nat
  arrives : Nat

def orders : List Period → Nat
  | [] => 0
  | m :: ms => m.due + orders ms

def supply : List Period → Nat
  | [] => 0
  | m :: ms => m.arrives + supply ms

/-- Serve the current period first. Record a late order as a miss exactly once. -/
def missed (opening : Nat) : List Period → Nat
  | [] => 0
  | m :: ms => (m.due - (opening + m.arrives)) +
      missed (opening + m.arrives - m.due) ms

/-- Backward calculation of stock required before the first receipt. -/
def reserve : List Period → Nat
  | [] => 0
  | m :: ms => m.due + reserve ms - m.arrives

theorem gap (ms : List Period) (s : Nat) : missed s ms = reserve ms - s := by
  induction ms generalizing s with
  | nil => simp [missed, reserve]
  | cons m ms ih =>
    rw [missed, reserve, ih]
    omega

/-- Check every prefix, including the first. Extra stock can never create a miss. -/
theorem all_prefixes (ms : List Period) (s : Nat) :
    reserve ms ≤ s ↔
    ∀ n ≤ ms.length, orders (ms.take n) ≤ s + supply (ms.take n) := by
  induction ms generalizing s with
  | nil => simp [reserve, orders]
  | cons m ms ih =>
    rw [reserve]
    constructor
    · intro h n hn
      cases n with
      | zero => simp [orders]
      | succ n =>
        simp only [List.length_cons] at hn
        have aft : reserve ms ≤ s + m.arrives - m.due := by omega
        have b := (ih _).mp aft n (by omega)
        rw [List.take_succ_cons, orders, supply]
        omega
    · intro h
      have first := h 1 (by simp)
      simp [orders, supply] at first
      have aft : reserve ms ≤ s + m.arrives - m.due := by
        apply (ih _).mpr
        intro n hn
        have b := h (n+1) (by simp [hn])
        rw [List.take_succ_cons, orders, supply] at b
        omega
      omega

/-- Add k compatible units per period, starting after exactly lag periods. -/
def contract (lag k : Nat) : List Period → List Period
  | [] => []
  | m :: ms =>
    ⟨m.due, m.arrives + (if lag = 0 then k else 0)⟩ :: contract (lag-1) k ms

theorem length_contract (ms : List Period) (lag k : Nat) :
    (contract lag k ms).length = ms.length := by
  induction ms generalizing lag with
  | nil => rfl
  | cons m ms ih => simp [contract, ih]

theorem totals (ms : List Period) (lag k n : Nat) (h : n ≤ ms.length) :
    orders ((contract lag k ms).take n) = orders (ms.take n) ∧
    supply ((contract lag k ms).take n) = supply (ms.take n) + (n-lag)*k := by
  induction ms generalizing n lag with
  | nil =>
    have : n = 0 := by simpa using h
    simp [this]
  | cons m ms ih =>
    cases n with
    | zero => simp
    | succ n =>
      have q := ih (lag-1) n (by simpa using h)
      simp only [contract, List.take_succ_cons, orders, supply, q.1, q.2, true_and]
      cases lag with
      | zero =>
        simp only [Nat.zero_sub, Nat.sub_zero, ↓reduceIte, Nat.succ_mul]
        omega
      | succ r => simp [Nat.add_assoc]

theorem contract_iff (ms : List Period) (s lag k : Nat) :
    missed s (contract lag k ms) = 0 ↔
    ∀ n ≤ ms.length, orders (ms.take n) ≤ s + supply (ms.take n) + (n-lag)*k := by
  rw [gap, Nat.sub_eq_zero_iff_le, all_prefixes, length_contract]
  constructor
  · intro h n hn
    have e := h n hn
    rw [(totals ms lag k n hn).1, (totals ms lag k n hn).2] at e
    exact Nat.add_assoc s _ _ ▸ e
  · intro h n hn
    rw [(totals ms lag k n hn).1, (totals ms lag k n hn).2, ← Nat.add_assoc]
    exact h n hn

/-- An early prefix can rule out every late addition, regardless of its size. -/
theorem too_late (ms : List Period) (s lag n : Nat) (hn : n ≤ ms.length)
    (early : n ≤ lag) (gap : s + supply (ms.take n) < orders (ms.take n)) :
    ∀ k, 0 < missed s (contract lag k ms) := by
  intro k
  apply Nat.pos_of_ne_zero
  intro h
  have b := (contract_iff _ _ _ _).mp h n hn
  rw [Nat.sub_eq_zero_of_le early, Nat.zero_mul, Nat.add_zero] at b
  exact Nat.not_le.mpr gap b

end ResearchLab.Replacement
