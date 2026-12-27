import ResearchLab.Economics.Autonomy

namespace Studies.Autonomy

open ResearchLab.Autonomy

/-- Three alternative supplies. Inventory is the number of extra units left
from seven kits. A unit uses one kit to enter service and never retires. -/
def inventory (x : ℕ) := 8 - x
def flow (_ : ℕ) := 4
def scalable (x : ℕ) := x
def full (t : ℕ) := 2 ^ t

theorem identical (order : ℕ → ℕ) (t : ℕ) (h : t ≤ 3) :
    active inventory order t = active flow order t ∧
    active flow order t = active scalable order t := by
  constructor
  · apply same_start _ _ _ 2 _ _ h
    intro x hx
    unfold inventory flow
    omega
  · apply same_start _ _ _ 2 _ _ h
    intro x hx
    unfold flow scalable
    omega

/-- Five is the first fourth-round order that separates all three at once. -/
theorem test_size (n : ℕ) (h : 0 < n) :
    let order t := if t = 3 then n else full t
    active inventory order 4 < active flow order 4 ∧
      active flow order 4 < active scalable order 4 ↔ 5 ≤ n := by
  change 8 + min n 0 < 8 + min n 4 ∧ 8 + min n 4 < 8 + min n 8 ↔ _
  omega

theorem ten :
    active inventory full 10 = 8 ∧ active flow full 10 = 36 ∧
    active scalable full 10 = 1024 := by decide

theorem unavoidable (estimate : ℕ) :
    active inventory full 10 + 508 ≤ estimate ∨
    estimate + 508 ≤ active scalable full 10 := by
  exact miss _ _ _ _ (by decide)

/-- One outlier is enough to reverse the ordering. The simulated value
overstates the winner by 101 points. The other 999 values are accurate. -/
def actual (i : Fin 1000) : ℤ := if i.val < 10 then 100 else 0
def proxy (i : Fin 1000) : ℤ := if i.val = 999 then 101 else actual i

theorem outlier :
    (∀ i : Fin 1000, i.val ≠ 999 → proxy i = actual i) ∧
    (∀ i : Fin 1000, i.val ≠ 999 → proxy i < proxy 999) ∧
    actual 999 + 100 = actual 0 := by
  refine ⟨?_, ?_, by decide⟩
  · intro i h
    simp [proxy, h]
  · intro i h
    have : proxy 999 = 101 := by decide
    rw [this]
    simp only [proxy, if_neg h, actual]
    split <;> decide

/-- The two-error bound can be attained when the proxy scores tie. -/
theorem tight :
    let truth (x : Bool) : ℤ := if x then 96 else 100
    let score (_ : Bool) : ℤ := 98
    score false = score true ∧
    truth false ≤ truth true + 2 + 2 ∧ truth true + 2 + 2 = truth false := by
  intro truth score
  exact ⟨rfl, transfer truth score true false 2 2 (by decide) (by decide) (by decide),
    by decide⟩

/-- Two tiers of accepted ads. Prices and costs in cents. -/
def demand (p : ℕ) := if p ≤ 20 then 8000 else if p ≤ 30 then 5000 else 0

theorem bids (p : ℕ) :
    contribution demand 10 30 p ≤ contribution demand 10 30 29 ∧
    contribution demand 10 20 p ≤ contribution demand 10 20 19 ∧
    contribution demand 7 20 p ≤ contribution demand 7 20 19 := by
  change contribution demand 10 30 p ≤ 95000 ∧
    contribution demand 10 20 p ≤ 72000 ∧ contribution demand 7 20 p ≤ 96000
  unfold contribution demand
  split_ifs <;> omega

/-- One million first attempts. An ordinary cycle takes 3,600,000 μs.
Charge six cycles per extra multiple pick, one per avoided miss. -/
def faster (extra delay : ℕ) : Prop :=
  1000000 * delay + 3600000 * (6 * extra) < 3600000 * 4295

theorem latency (extra delay : ℕ) (lower : 400 ≤ extra) (upper : extra ≤ 600) :
    (faster 500 delay ↔ delay < 4662) ∧
    (delay < 2502 → faster extra delay) ∧ (6822 ≤ delay → ¬ faster extra delay) := by
  unfold faster
  omega

def comparison : List (String × List ℕ) :=
  [("stock", (List.range 11).map (active inventory full)),
   ("flow", (List.range 11).map (active flow full)),
   ("scalable", (List.range 11).map (active scalable full)),
   ("scores", [(actual 0).toNat, (proxy 0).toNat, (actual 999).toNat, (proxy 999).toNat]),
   ("tiers", [30, demand 30, 20, demand 20 - demand 30]),
   ("initial", [30, 10, 29, demand 29, contribution demand 10 30 29]),
   ("cheaper_outside", [20, 10, 19, demand 19, contribution demand 10 20 19]),
   ("adobe_cost_falls", [20, 7, 19, demand 19, contribution demand 7 20 19]),
   ("parity", [10, 10, contribution demand 10 10 9]),
   ("robot", [1000000, 1000, 4295, 500, 400, 600, 1, 6, 2502, 4662, 6822])]

end Studies.Autonomy
