import Mathlib.Data.Int.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! One period. A bypass technology avoids the first stage only.
Count intermediates in compatible output equivalents. No storage
across periods, common ownership or simultaneous qualification is inferred. -/
namespace ResearchLab.StageShare

structure Route where
  first : ℕ
  bypass : ℕ
  second : ℕ
  finish : ℕ

variable (r : Route)

/-- Two inputs can split one order. Both consume downstream slots. -/
def Fits (n : ℕ) : Prop := ∃ a b : ℕ,
  a ≤ r.first ∧ b ≤ r.bypass ∧ n = a + b ∧ n ≤ r.second ∧ n ≤ r.finish

def deliver : ℕ := min (r.first + r.bypass) (min r.second r.finish)

theorem exact_max (n : ℕ) : Fits r n ↔ n ≤ deliver r := by
  unfold Fits deliver
  constructor
  · rintro ⟨a,b,h₁,h₂,h₃,h₄,h₅⟩
    omega
  · intro h
    exact ⟨min n r.first, n - r.first, by omega, by omega, by omega, by omega, by omega⟩

theorem attain : Fits r (deliver r) := (exact_max r _).mpr le_rfl

theorem extra_line (x : ℕ) :
    deliver {r with finish := r.finish + x} - deliver r =
      min x (min (r.first+r.bypass) r.second - r.finish) := by
  simp only [deliver]
  omega

theorem expand_first (k n : ℕ) :
    Fits {r with first := k * r.first} n ↔
    n - r.bypass ≤ k*r.first ∧ n ≤ r.second ∧ n ≤ r.finish := by
  rw [exact_max]
  simp only [deliver]
  omega

/-- One outside intermediate already embodies a first-stage unit. The two
stage deficits overlap, so adding them can count the same need twice. -/
theorem missing (n : ℕ) (hn : n ≤ r.finish) (stock : ℕ) :
    Fits {r with second := r.second + stock, first := r.first + stock} n ↔
    max (n - (r.first + r.bypass)) (n - r.second) ≤ stock := by
  rw [exact_max]
  simp only [deliver]
  omega

theorem surplus (n : ℕ) (hn : n ≤ r.finish) :
    n - deliver r = max (n - (r.first + r.bypass)) (n - r.second) := by
  unfold deliver
  omega

/-- Signed input deficit. Scale supply and carry by the denominator of
the input requirement too. Positive means the benchmark is short. -/
def short (unitCost units supply carry : ℤ) : ℤ :=
    unitCost * units - (supply + carry)

theorem widens (k m₀ m₁ c₀ c₁ s₀ s₁ : ℤ) :
    short k m₀ c₀ s₀ < short k m₁ c₁ s₁ ↔
    c₁ - c₀ + (s₁ - s₀) < k * (m₁ - m₀) := by
  rw [mul_sub]
  unfold short
  omega

/-- Absolute gain and share of the two-site total have different cutoffs.
The strict inequality on the left cross-multiplies the two shares. -/
theorem share (a b x y : ℕ) :
    a * (a + x + (b + y)) < (a + x) * (a + b) ↔ a * y < b * x := by
  constructor <;> intro h <;> nlinarith

/-- A common percentage change leaves the initial share unchanged. -/
theorem uniform (a b k : ℕ) :
    a * (k * a + k * b) = k * a * (a + b) := by ring

end ResearchLab.StageShare
