import Mathlib.Algebra.Group.Defs
import Mathlib.Order.Monotone.Basic
import Mathlib.Data.Nat.Basic

/-! A working line can commission at most one more per round. Each additional
line needs a complete outside kit. Kits can be stored and lines survive.
The ceiling at date t includes the seed lines and all kits received by t. -/
namespace ResearchLab.CopyDeadline

def installed (cap : ℕ → ℕ) : ℕ → ℕ
  | 0 => cap 0
  | n + 1 => min (installed cap n * 2) (cap (n + 1))

theorem limited (cap : ℕ → ℕ) (n : ℕ) : installed cap n ≤ cap n := by
  cases n with
  | zero => exact le_rfl
  | succ n => exact min_le_right _ _

/-- A nondecreasing supply ceiling makes the greedy trajectory feasible. -/
theorem survives {cap : ℕ → ℕ} (h : Monotone cap) (n : ℕ) :
    installed cap n ≤ installed cap (n + 1) := by
  rw [installed]
  exact le_min (by omega) ((limited cap n).trans (h (Nat.le_succ n)))

/-- This also bounds schedules with lost time or scrapped equipment. -/
theorem optimal {cap run : ℕ → ℕ} (kits : ∀ t, run t ≤ cap t)
    (work : ∀ t, run (t + 1) ≤ run t * 2) (n : ℕ) : run n ≤ installed cap n := by
  induction n with
  | zero => exact kits 0
  | succ n ih =>
    rw [installed]
    exact le_min ((work n).trans (Nat.mul_le_mul_right 2 ih)) (kits _)

/-- Deliveries later than j cannot replace descendants lost by j. -/
theorem deadline (cap : ℕ → ℕ) {j n : ℕ} (h : j ≤ n) :
    installed cap n ≤ cap j * 2 ^ (n - j) := by
  induction n with
  | zero =>
    have hj : j = 0 := by omega
    simp [hj, installed]
  | succ n ih =>
    by_cases e : j = n + 1
    · subst j
      simpa using limited cap (n + 1)
    have hj : j ≤ n := by omega
    rw [show n + 1 - j = n - j + 1 by omega, Nat.pow_succ, ← Nat.mul_assoc, installed]
    exact (min_le_left _ _).trans (Nat.mul_le_mul_right 2 (ih hj))

/-- At least one of those deadline bounds is attained exactly. -/
theorem binding (cap : ℕ → ℕ) (n : ℕ) :
    ∃ j ≤ n, installed cap n = cap j * 2 ^ (n - j) := by
  induction n with
  | zero => exact ⟨0, le_rfl, by simp [installed]⟩
  | succ n ih =>
    rcases ih with ⟨j, hj, eq⟩
    by_cases h : installed cap n * 2 ≤ cap (n + 1)
    · refine ⟨j, by omega, ?_⟩
      rw [installed, min_eq_left h, eq, show n + 1 - j = n - j + 1 by omega,
          Nat.pow_succ, Nat.mul_assoc]
    · exact ⟨n + 1, le_rfl, by rw [installed, min_eq_right (le_of_not_ge h)]; simp⟩

theorem reaches (cap : ℕ → ℕ) (n goal : ℕ) :
    goal ≤ installed cap n ↔ ∀ j ≤ n, goal ≤ cap j * 2 ^ (n - j) := by
  constructor
  · exact fun h _ hj => h.trans (deadline cap hj)
  · intro h
    rcases binding cap n with ⟨j, hj, eq⟩
    rw [eq]
    exact h j hj

end ResearchLab.CopyDeadline
