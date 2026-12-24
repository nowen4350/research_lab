import ResearchLab.Economics.JobQueue
import ResearchLab.Economics.CurtailedStorage

/-! Conditions any feasible schedule must satisfy. Each hour may be charged
against the processing rate or against the energy available. A continuous run
charged to energy can draw at most one battery's worth of extra power. -/

namespace ResearchLab.JobQueue
open ResearchLab.CurtailedStorage

variable {E P : ℝ} {a g : ℕ → ℝ} {n : ℕ} {limit : ℕ → ℝ}

/-- Keeping the same spare space means carrying the extra battery size as charge. -/
theorem more {F R : ℝ} {room : ℕ → ℝ} (plan : Cyclic E P a g n limit)
    (battery : E ≤ F) (rate : P ≤ R) (extra : ∀ t ≤ n, limit t ≤ room t) :
    Cyclic F R a g n room := by
  obtain ⟨x, h, loop, bound⟩ := plan
  refine ⟨x, ⟨?_, ?_⟩, loop, fun t ht => (bound t ht).trans (extra t ht)⟩
  · intro t ht
    obtain ⟨l, m, u⟩ := h.1 t ht
    exact ⟨l, m, u.trans (add_le_add_right battery _)⟩
  · intro t ht
    obtain ⟨l, m, u⟩ := h.2 t ht
    exact ⟨l, m.trans rate, u⟩

/-- With no spare processing capacity, service in every slot is forced.
Even arbitrarily generous queue limits cannot reduce the required storage. -/
theorem flat_iff (q : ℝ) (hq : 0 ≤ q) (room : ∀ t ≤ n, 0 ≤ limit t) :
    Cyclic E q (fun _ => q) g n limit ↔ Repeats (fun t => g t - q) n E := by
  constructor
  · rintro ⟨x, h, loop, _⟩
    have mono (t : ℕ) (ht : t < n) : (x t).1 ≤ (x (t+1)).1 := by
      have := (h.2 t ht).2.1
      dsimp at this
      linarith
    have lower (t : ℕ) (ht : t ≤ n) : (x 0).1 ≤ (x t).1 := by
      induction t with
      | zero => exact le_rfl
      | succ t ih => exact (ih (by omega)).trans (mono t ht)
    have upper (t k : ℕ) (ht : t+k = n) : (x t).1 ≤ (x 0).1 := by
      induction k generalizing t with
      | zero => simp [show t = n by omega, loop]
      | succ k ih => exact (mono t (by omega)).trans (ih (t+1) (by omega))
    have eq (t : ℕ) (ht : t ≤ n) : (x t).1 = (x 0).1 :=
      le_antisymm (upper t (n-t) (by omega)) (lower t ht)
    refine ⟨fun t => E + (x t).1 - (x t).2, ?_, ?_, by simp [loop]⟩
    · intro t ht
      obtain ⟨_, l, u⟩ := h.1 t ht
      constructor <;> dsimp <;> linarith
    · intro t ht
      have := (h.2 t ht).2.2
      dsimp at *
      linarith [eq t (by omega), eq (t+1) ht]
  · rintro ⟨s, ok, step, loop⟩
    refine ⟨fun t => (0, E - s t), ⟨?_, ?_⟩, by simp [loop], room⟩
    · intro t ht
      obtain ⟨l, u⟩ := ok t ht
      unfold Valid
      dsimp
      exact ⟨le_rfl, by linarith, by linarith⟩
    · intro t ht
      have := step t ht
      unfold Allowed
      dsimp at *
      exact ⟨by linarith, by linarith, by linarith⟩

/-- Interpolate two repeatable schedules slot by slot. With the same arrivals
and supply, every point on the segment between two feasible designs works. -/
theorem mix {F R r : ℝ} {room : ℕ → ℝ} (hr : 0 ≤ r) (hr' : r ≤ 1)
    (one : Cyclic E P a g n limit) (two : Cyclic F R a g n room) :
    Cyclic (r*E + (1-r)*F) (r*P + (1-r)*R) a g n
      (fun t => r*limit t + (1-r)*room t) := by
  obtain ⟨x, ok, loop, bound⟩ := one
  obtain ⟨y, ok', loop', bound'⟩ := two
  let z := fun t => (r*(x t).1 + (1-r)*(y t).1, r*(x t).2 + (1-r)*(y t).2)
  have combine {u v w s : ℝ} (hu : u ≤ v) (hw : w ≤ s) :
      r*u + (1-r)*w ≤ r*v + (1-r)*s :=
    add_le_add (mul_le_mul_of_nonneg_left hu hr)
      (mul_le_mul_of_nonneg_left hw (sub_nonneg.mpr hr'))
  refine ⟨z, ⟨?_, ?_⟩, by simp [z, loop, loop'], fun t ht => combine (bound t ht) (bound' t ht)⟩
  · intro t ht
    obtain ⟨lo, md, hi⟩ := ok.1 t ht
    obtain ⟨lo', md', hi'⟩ := ok'.1 t ht
    refine ⟨?_, combine md md', ?_⟩ <;> dsimp [z]
    · linarith [combine lo lo']
    · linarith [combine hi hi']
  · intro t ht
    obtain ⟨lo, md, hi⟩ := ok.2 t ht
    obtain ⟨lo', md', hi'⟩ := ok'.2 t ht
    unfold Allowed
    dsimp [z]
    exact ⟨by linarith [combine lo lo'], by linarith [combine md md'],
      by linarith [combine hi hi']⟩

def readState (energy : Bool) (x : State) : ℝ := if energy then x.2 else x.1

/-- True selects energy, false selects the processing cap. Deduct E once
at the end of each selected energy run. The final flag closes the last run. -/
def debit (E P : ℝ) (a g : ℕ → ℝ) (energy : ℕ → Bool) (t : ℕ) : ℝ :=
  a t - (if energy t then g t else P) -
    (if energy t && !energy (t+1) then E else 0)

theorem debit_le {x : ℕ → State} (plan : Plan E P a g n x)
    (flag : ℕ → Bool) (i k : ℕ) (h : i+k ≤ n) :
    net (debit E P a g flag) (i+k) - net (debit E P a g flag) i ≤
      readState (flag (i+k)) (x (i+k)) - readState (flag i) (x i) := by
  induction k with
  | zero => simp
  | succ k ih =>
    have prior := ih (by omega)
    rw [← Nat.add_assoc, net_succ]
    have single (t : ℕ) (ht : t < n) :
        debit E P a g flag t ≤ readState (flag (t+1)) (x (t+1)) - readState (flag t) (x t) := by
      obtain ⟨_, l, u⟩ := plan.1 (t+1) ht
      obtain ⟨_, r, e⟩ := plan.2 t ht
      cases p : flag t <;> cases q : flag (t+1) <;>
        simp only [debit, readState, p, q, Bool.not_true, Bool.not_false, Bool.false_and,
          Bool.true_and, Bool.false_eq_true, if_false, if_true] <;> linarith
    linarith [single (i+k) (by omega)]

theorem window_bound (plan : Cyclic E P a g n limit) (flag : ℕ → Bool)
    (i k : ℕ) (h : i+k ≤ n) (stop : flag (i+k) = false) :
    net (debit E P a g flag) (i+k) - net (debit E P a g flag) i ≤ limit (i+k) := by
  obtain ⟨x, ok, _, room⟩ := plan
  have cut := debit_le ok flag i k h
  obtain ⟨l, m, _⟩ := ok.1 i (by omega)
  cases init : flag i <;> simp [readState, init, stop] at cut <;> linarith [room _ h]

theorem loop_bound (plan : Cyclic E P a g n limit) (flag : ℕ → Bool)
    (loop : flag n = flag 0) : net (debit E P a g flag) n ≤ 0 := by
  obtain ⟨x, ok, eq, _⟩ := plan
  have := debit_le ok flag 0 n (by omega)
  simpa [net, eq, loop] using this

end ResearchLab.JobQueue
