import ResearchLab.Economics.JobQueue
import Mathlib.Tactic.Ring

/-! A mean path is optimistic for the terminal queue. The effect on a choice
between two processor speeds depends on their *difference* in optimism.
A change in the level of all costs by the same amount has no effect. -/

namespace ResearchLab.QueueDecision

open JobQueue

variable {ι : Type*} (days : Finset ι) (w : ι → ℝ)
    (jobs power : ι → ℕ → ℝ) (n : ℕ) (E : ℝ)

/-- Backlog of the weighted mean trajectory, ending after n slots. -/
def proxy (p : ℝ) : ℝ :=
  (run E p (fun t => ∑ i ∈ days, w i * jobs i t)
    (fun t => ∑ i ∈ days, w i * power i t) (0,E) n).1

/-- Weighted mean of individually optimal terminal backlogs. -/
def risk (p : ℝ) : ℝ :=
  ∑ i ∈ days, w i * (run E p (jobs i) (power i) (0,E) n).1

/-- No restriction on the cost of a processor. This bound uses the *same*
population on both sides. The comparator need not be optimal. -/
theorem training_bound (p q : ℝ) (cost : ℝ → ℝ)
    (ha : ∀ i ∈ days, 0 ≤ w i) (hw : ∑ i ∈ days, w i = 1)
    (hE : 0 ≤ E) (data : ∀ i ∈ days, Inputs q (jobs i) (power i) n)
    (pick : proxy days w jobs power n E p + cost p ≤ proxy days w jobs power n E q + cost q) :
    risk days w jobs power n E p + cost p - (risk days w jobs power n E q + cost q) ≤
    risk days w jobs power n E p - proxy days w jobs power n E p := by
  have h : proxy days w jobs power n E q ≤ risk days w jobs power n E q :=
    average_le E q days w ha hw jobs power n hE data
  linarith

/-- Even out of sample, only shifts that differ across actions can overturn
a lead. A tie in the prediction puts no margin in reserve. -/
theorem switch_iff (predP predQ actualP actualQ : ℝ) :
    actualQ < actualP ↔ predQ - predP < (actualP - predP) - (actualQ - predQ) := by
  constructor <;> intro <;> linarith

/-- Additional squared error from using a feature adjustment d over baseline b. -/
theorem added_loss (b d y : ℝ) :
    (b + d - y)^2 - (b - y)^2 = d^2 - 2*d*(y-b) := by ring

/-- On a fixed menu, increasing the linear penalty can only lower the chosen rate.
Both selections may tie with other choices. -/
theorem price_order (f : ℝ → ℝ) {x y p q : ℝ} (h : x < y)
    (first : f p + x*(p-1) ≤ f q + x*(q-1))
    (next : f q + y*(q-1) ≤ f p + y*(p-1)) : q ≤ p := by
  by_contra! hq
  linarith [mul_pos (sub_pos.mpr h) (sub_pos.mpr hq)]

/-- Raising the rate by d cannot save more than d in any slot. The
bound must track unused space as well as unfinished work. -/
theorem rate_bound (a g : ℕ → ℝ) (x : State) (p q : ℝ) (hp : p ≤ q) :
    (run E p a g x n).1 ≤ (run E q a g x n).1 + n*(q-p) ∧
    (run E p a g x n).2 ≤ (run E q a g x n).2 + n*(q-p) := by
  induction n with
  | zero => simp [run]
  | succ k ih =>
    obtain ⟨u, v⟩ := ih
    have step (c : ℝ) :
        max 0 (max ((run E p a g x k).1 + a k - p)
                    ((run E p a g x k).2 + a k - g k - c)) ≤
        max 0 (max ((run E q a g x k).1 + a k - q)
                    ((run E q a g x k).2 + a k - g k - c)) + ↑(k+1)*(q-p) := by
      rw [← max_add_add_right, ← max_add_add_right, Nat.cast_succ]
      have t := mul_nonneg (Nat.cast_nonneg (α := ℝ) k) (sub_nonneg.mpr hp)
      exact max_le_max (by linarith) (max_le_max (by linarith) (by linarith))
    simp only [run, push]
    exact ⟨step E, by simpa only [sub_zero] using step 0⟩

/-- With both caps at least their respective totals, the only possible
shortfall is aggregate work minus energy. Starts empty on both sides. -/
theorem relaxed (a g : ℕ → ℝ) (P : ℝ)
    (nn : ∀ t < n, 0 ≤ a t ∧ 0 ≤ g t)
    (capacity : ∑ t ∈ Finset.range n, a t ≤ P) (store : ∑ t ∈ Finset.range n, g t ≤ E) :
    let left := (∑ t ∈ Finset.range n, a t) - (∑ t ∈ Finset.range n, g t)
    run E P a g (0,E) n = (max 0 left, E + left) := by
  induction n with
  | zero => simp [run]
  | succ k ih =>
    have h := nn k (by omega)
    simp only [Finset.sum_range_succ] at capacity store ⊢
    have h1 : 0 ≤ ∑ t ∈ Finset.range k, a t :=
      Finset.sum_nonneg fun t ht => (nn t (by have := Finset.mem_range.mp ht; omega)).1
    have h2 : 0 ≤ ∑ t ∈ Finset.range k, g t :=
      Finset.sum_nonneg fun t ht => (nn t (by have := Finset.mem_range.mp ht; omega)).2
    have prev := ih (fun t ht => nn t (by omega)) (by linarith) (by linarith)
    dsimp only at prev ⊢
    rw [run, prev]
    simp only [push]
    have low : max 0 ((∑ t ∈ Finset.range k, a t) - ∑ t ∈ Finset.range k, g t) +
        a k - P ≤ 0 := by
      rw [← max_add_add_right, ← max_sub_sub_right]
      exact max_le (by linarith) (by linarith)
    congr 1
    · rw [← max_assoc, max_eq_left low]
      congr 1
      ring
    · rw [← max_assoc, max_eq_left low, max_eq_right (by linarith)]
      ring

end ResearchLab.QueueDecision
