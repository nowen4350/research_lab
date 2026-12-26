import ResearchLab.Economics.Relief

/-! An outside producer can meet some part of a specified order. The
buyer can absorb a bounded loss. A concession must be valuable to the
sender, and prolongation after a concession is not profitable.
All quantities on both sides of the capacity comparison are accepted
units. A state's utility need not be in units of producer revenue. -/
namespace ResearchLab.Refusal

open ResearchLab.Relief

structure Terms where
  demand : ℕ
  value : ℕ
  cost : ℕ
  sunk : ℕ
  entry : ℕ
  prize : ℕ
  keep : ℕ → ℕ

variable (m : Terms)

def contest (y : ℕ) : Game :=
  ⟨m.value, m.sunk, (m.cost * (m.demand-y) : ℕ), m.entry, 0, m.prize,
    m.keep (m.demand-y), -1⟩

/-- A physical threshold for the policy response. The cost applies
only to the part that could still be avoided by a concession. -/
def absorb := m.value / m.cost
def necessary (tolerance : ℕ) := m.demand - tolerance

theorem refuse (y : ℕ) (hc : 0 < m.cost) (hp : m.entry < m.prize)
    (hk : 0 < m.keep (m.demand-y)) :
    ¬ changes (contest m y) ↔ necessary m (absorb m) ≤ y := by
  have div : m.demand-y ≤ m.value / m.cost ↔ (m.demand-y)*m.cost ≤ m.value :=
    Nat.le_div_iff_mul_le hc
  rw [Nat.mul_comm] at div
  have flip (r : ℕ) : m.demand - r ≤ y ↔ m.demand - y ≤ r := by omega
  rw [necessary,absorb,flip,div]
  have hl : 0 ≤ (contest m y).avoidable := Int.natCast_nonneg _
  rw [changes_iff _ (by simp [contest]) hl]
  simp only [contest]
  have h1 : (0 : ℤ) < (m.keep (m.demand-y) : ℤ) := by exact_mod_cast hk
  have h2 : (m.entry : ℤ) < (m.prize : ℤ) - 0 := by simpa using hp
  simp only [h1,h2,true_and,and_true,show (-1 : ℤ) ≤ 0 from by decide]
  constructor <;> intro h <;> omega

/-- Even when the sender would continue if challenged, spending to start
must also be worthwhile. Equality on entry favors staying out. -/
theorem no_start (y : ℕ) (hp : m.entry < m.prize) :
    starts (contest m y) = false ↔
    ¬ changes (contest m y) ∧ m.keep (m.demand-y) ≤ m.entry := by
  let g := contest m y
  have h0 : keeps g false = false := by simp [g,keeps,advantage,contest]
  have h1 : sender g true (keeps g true) = (m.keep (m.demand-y) : ℤ) - m.entry := by
    simp only [g,sender,keeps,advantage,contest,↓reduceIte,decide_eq_true_eq]
    split <;> omega
  have s : starts g = true ↔ supports g = false ∨ m.entry < m.keep (m.demand-y) := by
    unfold starts offer
    cases h : supports g
    · rw [h0]
      simp [sender,g,contest,hp]
    · rw [h1]
      simp only [g,contest,decide_eq_true_eq,Bool.true_eq_false,false_or]
      omega
  change starts g = false ↔ ¬ changes g ∧ _
  unfold changes
  cases h : supports g <;> cases e : starts g <;>
    simp [h,e] at s ⊢ <;> omega

/-- t bounds the shortage for which initiating against resistance
does not pay. Only the current shortage has to satisfy this comparison. -/
theorem deter (y t : ℕ) (hc : 0 < m.cost) (hp : m.entry < m.prize)
    (hk : 0 < m.keep (m.demand-y))
    (ht : m.keep (m.demand-y) ≤ m.entry ↔ m.demand-y ≤ t) :
    starts (contest m y) = false ↔ necessary m (min (absorb m) t) ≤ y := by
  rw [no_start m y hp, refuse m y hc hp hk, ht]
  unfold necessary
  omega

/-- Partial identification from a range of tolerance estimates. In
between these thresholds two admissible tolerances disagree. -/
theorem bounds (y l h : ℕ) (hl : l ≤ h) :
    ((∀ r, l ≤ r → r ≤ h → necessary m r ≤ y) ↔ necessary m l ≤ y) ∧
    ((∃ r, l ≤ r ∧ r ≤ h ∧ necessary m r ≤ y) ↔ necessary m h ≤ y) := by
  constructor
  · refine ⟨fun f => f _ le_rfl hl, ?_⟩
    unfold necessary
    omega
  · refine ⟨?_, fun f => ⟨h,hl,le_rfl,f⟩⟩
    rintro ⟨r,_,hr,hy⟩
    unfold necessary at *
    omega

/-- Strict share gain of the first site and independent supply at least
need for the receiver. A and B are original outputs, C the first site's
new output. The original quantities must be positive for a share reading. -/
def compatible (a b c need y : ℕ) := need ≤ y ∧ a*y < c*b

theorem range_iff (a b c need y : ℕ) (ha : 0 < a) (hp : 0 < c*b) :
    compatible a b c need y ↔ need ≤ y ∧ y ≤ (c*b-1)/a := by
  rw [compatible,Nat.le_div_iff_mul_le ha,Nat.mul_comm y a]
  omega

/-- Any integer production within the interval [base, cap] is available.
The condition also works when additional volume comes only in set lots
if the smallest feasible volume meeting the order is supplied as base. -/
theorem exists_iff (a b c need base cap : ℕ) (ha : 0 < a) (hp : 0 < c*b) :
    (∃ y : ℕ, base ≤ y ∧ y ≤ cap ∧ compatible a b c need y) ↔
      max base need ≤ min cap ((c*b-1)/a) := by
  constructor
  · rintro ⟨y,l,u,f⟩
    have := (range_iff _ _ _ _ _ ha hp).mp f
    omega
  · intro h
    exact ⟨max base need,by omega,by omega,(range_iff _ _ _ _ _ ha hp).mpr (by omega)⟩

end ResearchLab.Refusal
