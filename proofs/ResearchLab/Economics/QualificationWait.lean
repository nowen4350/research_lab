import Mathlib.Data.Int.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! A line must cover negative margins until qualification. Normal years
fund no losses in advance unless their surplus has already arrived.
The incumbent earns a terminal prize only if the line closes. It forgoes
a fixed surplus in each discount year. Income is measured relative to
normal prices. Qualification and the prize have fixed dates. -/

namespace ResearchLab.QualificationWait

structure Market where
  years : ℕ
  buffer : ℕ
  burn : ℕ
  normal : ℕ
  cost : ℕ
  prize : ℕ

variable (m : Market)

/-- A sequence up to the first liquidity shortfall. True means a discount.
Only prefixes are needed, since a discount after closure wastes money. -/
def low : List Bool → ℕ
  | [] => 0
  | b :: rest => (if b then 1 else 0) + low rest

def closes (fund : ℕ) (s : List Bool) : Prop :=
  m.buffer + fund + (s.length - low s)*m.normal < low s*m.burn

def Profitable (fund : ℕ) : Prop :=
  ∃ s : List Bool, s.length ≤ m.years ∧ closes m fund s ∧ low s * m.cost < m.prize

theorem low_le (s : List Bool) : low s ≤ s.length := by
  induction s with
  | nil => simp [low]
  | cons b t ih => cases b <;> simp [low] <;> omega

theorem continuous (n : ℕ) : low (List.replicate n true) = n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [List.replicate_succ, low, ih]
    simp [Nat.add_comm]

/-- Placing all discounts first weakly reduces available cash at the
critical date. Hence every profitable path has a contiguous witness. -/
theorem prefix_iff (fund : ℕ) : Profitable m fund ↔
    ∃ n : ℕ, n ≤ m.years ∧ m.buffer + fund < n*m.burn ∧ n*m.cost < m.prize := by
  constructor
  · rintro ⟨s,hd,hs,hp⟩
    unfold closes at hs
    exact ⟨low s, le_trans (low_le s) hd, by omega, hp⟩
  · rintro ⟨n,hn,hs,hp⟩
    refine ⟨List.replicate n true, by simpa, ?_, by simpa [continuous]⟩
    simpa [closes, continuous] using hs

/-- Maximum number of discounts with strictly positive net return
conditional on closure. Break-even never induces a discount. -/
def limit : ℕ := min m.years ((m.prize - 1) / m.cost)

def minimum : ℕ := limit m * m.burn - m.buffer

theorem affordable_iff (hc : 0 < m.cost) (hp : 0 < m.prize) (n : ℕ) :
    n ≤ limit m ↔ n ≤ m.years ∧ n*m.cost < m.prize := by
  rw [limit, Nat.le_min, Nat.le_div_iff_mul_le hc]
  omega

/-- The formula also works at prize zero by natural subtraction. -/
theorem funded (hc : 0 < m.cost) (fund : ℕ) :
    ¬ Profitable m fund ↔ minimum m ≤ fund := by
  rw [prefix_iff, minimum]
  by_cases hp : 0 < m.prize
  · have a := affordable_iff m hc hp
    constructor
    · intro h
      obtain ⟨hy, hz⟩ := (a (limit m)).mp le_rfl
      have hn : ¬ m.buffer + fund < limit m * m.burn :=
        fun e => h ⟨_,hy,e,hz⟩
      omega
    · rintro h ⟨n,hy,hs,hz⟩
      have := Nat.mul_le_mul_right m.burn ((a n).mpr ⟨hy,hz⟩)
      omega
  · simp [limit, show m.prize = 0 by omega]

/-- The earliest possible closure, if it is both feasible and profitable. -/
def first (fund : ℕ) := (m.buffer + fund) / m.burn + 1

theorem first_iff (hb : 0 < m.burn) (fund n : ℕ) :
    first m fund ≤ n ↔ m.buffer + fund < n*m.burn := by
  have h : n ≤ (m.buffer + fund) / m.burn ↔ n*m.burn ≤ m.buffer + fund :=
    Nat.le_div_iff_mul_le hb
  unfold first
  omega

theorem first_best (hb : 0 < m.burn) (fund : ℕ) (h : Profitable m fund) :
    Profitable m fund ∧ first m fund ≤ m.years ∧ first m fund*m.cost < m.prize ∧
    ∀ s, closes m fund s → first m fund*m.cost ≤ low s * m.cost := by
  obtain ⟨n,hy,hs,hz⟩ := (prefix_iff m fund).mp h
  have hn := (first_iff m hb fund n).mpr hs
  refine ⟨h,le_trans hn hy,lt_of_le_of_lt (Nat.mul_le_mul_right _ hn) hz,?_⟩
  intro s hs'
  unfold closes at hs'
  exact Nat.mul_le_mul_right _ ((first_iff m hb fund (low s)).mpr (by omega))

/-- The buyer values survival by b and compares the least effective
up-front grant with zero. Funding exactly at cost loses the tie. -/
def grant (b : ℕ) := if minimum m < b then minimum m else 0

def net (b fund : ℕ) : ℤ := (if minimum m ≤ fund then (b : ℤ) else 0) - fund

theorem buyer_best (b fund : ℕ) : net m b fund ≤ net m b (grant m b) := by
  unfold grant net
  split_ifs <;> omega

theorem outcome (hc : 0 < m.cost) (b : ℕ) :
    ¬ Profitable m (grant m b) ↔ minimum m = 0 ∨ minimum m < b := by
  rw [funded m hc]
  unfold grant
  split <;> omega

theorem late (hc : 0 < m.cost) (fund : ℕ) :
    Profitable m fund ↔ fund < minimum m := by
  rw [← not_le, ← funded m hc, not_not]

/-- A secured line and cash of equal size cover the same prefixes.
The line is drawn only beyond the original buffer. -/
def draw (s : List Bool) := low s*m.burn - (m.buffer + (s.length - low s)*m.normal)

theorem line (fund : ℕ) (s : List Bool) :
    closes m fund s ↔ fund < draw m s := by
  unfold closes draw
  omega

theorem uncalled : draw m [] = 0 := by simp [draw, low]

/-- The most expensive strictly profitable number of discounts can
always be paid for exactly at the least sufficient commitment. -/
theorem last_covered (hc : 0 < m.cost) (s : List Bool)
    (hy : s.length ≤ m.years) (hv : low s * m.cost < m.prize) :
    draw m s ≤ minimum m := by
  by_contra! h
  exact ((funded m hc _).mpr le_rfl) ⟨s,hy,(line m _ s).mpr h,hv⟩

/-- A faster acceptance date may coexist with a larger bill. The
threshold uses the new burn and rival's willingness to persist. -/
theorem dearer (m' : Market) :
    minimum m < minimum m' ↔ m'.buffer + minimum m < limit m' * m'.burn := by
  unfold minimum
  omega

/-- An earlier acceptance date alone cannot increase the grant, even if
the rival was already unwilling to discount all the way to acceptance. -/
theorem earlier (days : ℕ) (hy : days ≤ m.years) :
    minimum {m with years := days} ≤ minimum m := by
  have h : limit {m with years := days} ≤ limit m := by
    simp only [limit]
    omega
  exact Nat.sub_le_sub_right (Nat.mul_le_mul_right _ h) _

/-- A single market with the same total closure prize gives identical
revealed choices across all buffers. Its two components are not identified. -/
theorem same_prize (business political other gain : ℕ)
    (h : business + political = other + gain) (fund : ℕ) :
    Profitable {m with prize := business + political} fund ↔
      Profitable {m with prize := other + gain} fund := by rw [h]

end ResearchLab.QualificationWait
