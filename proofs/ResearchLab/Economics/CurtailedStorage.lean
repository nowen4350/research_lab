import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! Lossless storage with unlimited rates over a repeating cycle. Surplus
energy may be spilled. Each net step is supply less a constant load. -/

namespace ResearchLab.CurtailedStorage

open Finset

/-- Net energy through the first k periods. -/
def net (d : ℕ → ℝ) (k : ℕ) : ℝ := ∑ t ∈ range k, d t

/-- A level within capacity that repeats after n periods. Any energy may be spilled. -/
def Repeats (d : ℕ → ℝ) (n : ℕ) (cap : ℝ) : Prop :=
  ∃ s : ℕ → ℝ, (∀ t ≤ n, 0 ≤ s t ∧ s t ≤ cap) ∧ (∀ t < n, s (t+1) ≤ s t + d t) ∧ s n = s 0

/-- Keep everything that fits and spill only when full. -/
def fill (d : ℕ → ℝ) (cap start : ℝ) : ℕ → ℝ
  | 0 => start
  | k + 1 => min cap (fill d cap start k + d k)

/-- Nonnegative total and every run of net need within capacity. The second
run goes from i to the end of the cycle and on to j in the next one. -/
def Fits (d : ℕ → ℝ) (n : ℕ) (cap : ℝ) : Prop :=
  0 ≤ net d n ∧
  (∀ i j, i ≤ j → j ≤ n → net d i - net d j ≤ cap) ∧
  (∀ i j, j ≤ i → i ≤ n → net d i - net d n - net d j ≤ cap)

theorem net_succ (d : ℕ → ℝ) (k : ℕ) : net d (k+1) = net d k + d k := sum_range_succ d k

theorem net_run (d : ℕ → ℝ) (i k : ℕ) :
    net d (i+k) = net d i + ∑ t ∈ range k, d (i+t) := by
  induction k with
  | zero => simp
  | succ k ih => rw [← Nat.add_assoc, net_succ, ih, sum_range_succ, add_assoc]

theorem drift {d s : ℕ → ℝ} {n : ℕ} (step : ∀ t < n, s (t+1) ≤ s t + d t)
    (i k : ℕ) (h : i + k ≤ n) : s (i+k) ≤ s i + net d (i+k) - net d i := by
  induction k with
  | zero => simp
  | succ k ih =>
    have := ih (by omega)
    have := step (i+k) (by omega)
    rw [← Nat.add_assoc, net_succ]
    linarith

theorem necessary {d : ℕ → ℝ} {n : ℕ} {cap : ℝ} (h : Repeats d n cap) : Fits d n cap := by
  obtain ⟨s, fits, step, cycle⟩ := h
  have move (i j : ℕ) (hij : i ≤ j) (hj : j ≤ n) : s j ≤ s i + net d j - net d i := by
    obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hij
    exact drift step i k hj
  have zero : net d 0 = 0 := sum_range_zero d
  refine ⟨?_, ?_, ?_⟩
  · have := move 0 n (Nat.zero_le _) le_rfl
    linarith
  · intro i j hij hj
    have := move i j hij hj
    linarith [(fits j hj).1, (fits i (hij.trans hj)).2]
  · intro i j hij hi
    have := move i n hi le_rfl
    have := move 0 j (Nat.zero_le _) (hij.trans hi)
    linarith [(fits j (hij.trans hi)).1, (fits i hi).2]

/-- Starting lower matters only until the store first fills. -/
theorem fill_start (d : ℕ → ℝ) (cap start : ℝ) (low : start ≤ cap) (k : ℕ) :
    fill d cap start k = min (start + net d k) (fill d cap cap k) := by
  induction k with
  | zero => simp [fill, net, low]
  | succ k ih =>
    rw [fill, ih, fill, net_succ, ← min_add_add_right, add_assoc, min_left_comm]

theorem fill_bound (d : ℕ → ℝ) (cap y : ℝ) (k : ℕ)
    (h : ∀ i ≤ k, y ≤ cap + net d k - net d i) : y ≤ fill d cap cap k := by
  induction k generalizing y with
  | zero => simpa [fill] using h 0 le_rfl
  | succ k ih =>
    rw [fill]
    refine le_min (by linarith [h (k+1) le_rfl]) ?_
    have := ih (y - d k) (fun i hi => by
      have := h i (by omega)
      rw [net_succ] at this
      linarith)
    linarith

/-- A repeating level exists that never spills unless the store is full. The
starting level is what a full store holds one cycle later. -/
theorem automatic {d : ℕ → ℝ} {n : ℕ} {cap : ℝ} (h : Fits d n cap) :
    ∃ start, (∀ t ≤ n, 0 ≤ fill d cap start t ∧ fill d cap start t ≤ cap) ∧
      fill d cap start n = start := by
  obtain ⟨total, inside, across⟩ := h
  have room : 0 ≤ cap := by simpa using inside 0 0 le_rfl (Nat.zero_le _)
  have top (x : ℝ) (hx : x ≤ cap) (k : ℕ) : fill d cap x k ≤ cap := by
    cases k with
    | zero => exact hx
    | succ k => exact min_le_left _ _
  refine ⟨fill d cap cap n, ?_, ?_⟩
  · intro t ht
    refine ⟨?_, top _ (top cap le_rfl n) t⟩
    rw [fill_start d cap _ (top cap le_rfl n)]
    refine le_min ?_ (fill_bound d cap 0 t fun i hi => by linarith [inside i t hi ht])
    have : -net d t ≤ fill d cap cap n := by
      apply fill_bound
      intro i hi
      rcases le_total t i with h | h
      · linarith [across i t h hi]
      · linarith [inside i t h ht]
    linarith
  · rw [fill_start d cap _ (top cap le_rfl n)]
    exact min_eq_right (by linarith)

/-- The exact test. Allowing stored energy to be thrown away gains nothing over
spilling only when full. -/
theorem repeats_iff (d : ℕ → ℝ) (n : ℕ) (cap : ℝ) : Repeats d n cap ↔ Fits d n cap := by
  refine ⟨necessary, fun h => ?_⟩
  obtain ⟨start, fits, cycle⟩ := automatic h
  exact ⟨fill d cap start, fits, fun t _ => min_le_right _ _, cycle⟩

end ResearchLab.CurtailedStorage
