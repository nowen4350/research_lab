import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/-! Work and energy in the same units. An arrival at the start of a slot can be
served immediately. The battery is lossless and has no power limit. A processor
can do at most P work in each slot. No task is served before arrival. -/

namespace ResearchLab.JobQueue

/-- First coordinate is work waiting. Second is waiting work plus unused
battery space. Lower in both coordinates is favorable. -/
abbrev State := ℝ × ℝ

def Valid (E : ℝ) (x : State) : Prop :=
  0 ≤ x.1 ∧ x.1 ≤ x.2 ∧ x.2 ≤ x.1 + E

/-- The battery charge is E plus waiting work minus the second coordinate. -/
def Allowed (P a g : ℝ) (x y : State) : Prop :=
  0 ≤ x.1 + a - y.1 ∧ x.1 + a - y.1 ≤ P ∧ x.2 + a - g ≤ y.2

theorem balance (E P a g : ℝ) (x y : State) :
    Allowed P a g x y ↔
      let done := x.1 + a - y.1
      0 ≤ done ∧ done ≤ P ∧ (E + y.1 - y.2) + done ≤ E + x.1 - x.2 + g := by
  unfold Allowed
  dsimp
  constructor <;> rintro ⟨u, v, h⟩ <;> exact ⟨u, v, by linarith⟩

/-- Serve as much as possible and keep all remaining energy that fits. -/
def push (E P a g : ℝ) (x : State) : State :=
  (max 0 (max (x.1 + a - P) (x.2 + a - g - E)),
   max 0 (max (x.1 + a - P) (x.2 + a - g)))

theorem step {E P a g : ℝ} {x : State} (hx : Valid E x)
    (hP : 0 ≤ P) (ha : 0 ≤ a) (hg : 0 ≤ g) :
    Valid E (push E P a g x) ∧ Allowed P a g x (push E P a g x) := by
  obtain ⟨b, gap, full⟩ := hx
  have hE : 0 ≤ E := by linarith
  let y := push E P a g x
  have b0 : 0 ≤ y.1 := le_max_left _ _
  have rate : x.1 + a - P ≤ y.1 := le_trans (le_max_left _ _) (le_max_right _ _)
  have energy : x.2 + a - g - E ≤ y.1 := le_trans (le_max_right _ _) (le_max_right _ _)
  have d0 : 0 ≤ y.2 := le_max_left _ _
  have d1 : x.1 + a - P ≤ y.2 := le_trans (le_max_left _ _) (le_max_right _ _)
  have d2 : x.2 + a - g ≤ y.2 := le_trans (le_max_right _ _) (le_max_right _ _)
  have served : y.1 ≤ x.1 + a := max_le (by linarith) (max_le (by linarith) (by linarith))
  change Valid E y ∧ Allowed P a g x y
  exact ⟨⟨b0, max_le d0 (max_le d1 (by linarith)),
    max_le (by linarith) (max_le (by linarith) (by linarith))⟩,
    ⟨by linarith, by linarith, d2⟩⟩

theorem least_step {E P a g : ℝ} {x y z : State} (h : x ≤ y)
    (hz : Valid E z) (hstep : Allowed P a g y z) :
    push E P a g x ≤ z := by
  obtain ⟨u, v⟩ := h
  obtain ⟨p, q, r⟩ := hz
  obtain ⟨_, s, t⟩ := hstep
  exact ⟨max_le p (max_le (by linarith) (by linarith)),
         max_le (by linarith) (max_le (by linarith) (by linarith))⟩

variable (E P : ℝ) (a g : ℕ → ℝ)

def Plan (n : ℕ) (x : ℕ → State) : Prop :=
  (∀ t ≤ n, Valid E (x t)) ∧ ∀ t < n, Allowed P (a t) (g t) (x t) (x (t+1))

def run (start : State) : ℕ → State
  | 0 => start
  | t+1 => push E P (a t) (g t) (run start t)

def Inputs (P : ℝ) (a g : ℕ → ℝ) (n : ℕ) : Prop :=
  0 ≤ P ∧ ∀ t < n, 0 ≤ a t ∧ 0 ≤ g t

theorem legal {n : ℕ} {start : State} (data : Inputs P a g n) (ok : Valid E start) :
    Plan E P a g n (run E P a g start) := by
  have good : ∀ t ≤ n, Valid E (run E P a g start t) := by
    intro t
    induction t with
    | zero => exact fun _ => ok
    | succ t ih =>
      intro ht
      exact (step (ih (by omega)) data.1 (data.2 t ht).1 (data.2 t ht).2).1
  exact ⟨good, fun t ht =>
    (step (good t (by omega)) data.1 (data.2 t ht).1 (data.2 t ht).2).2⟩

/-- No lookahead is needed to minimize total waiting work at any cutoff. -/
theorem optimal {n : ℕ} {start : State} {x : ℕ → State} (other : Plan E P a g n x)
    (h : start ≤ x 0) : ∀ t ≤ n, run E P a g start t ≤ x t := by
  intro t
  induction t with
  | zero => exact fun _ => h
  | succ t ih =>
    intro ht
    exact least_step (ih (by omega)) (other.1 (t+1) ht) (other.2 t ht)

/-- A cycle of slots acts on each coordinate by the maximum of three
terms. The coefficients can be negative. -/
def Row (f : State → ℝ) : Prop :=
  ∃ k u v : ℝ, ∀ x, f x = max k (max (x.1 + u) (x.2 + v))

theorem next_row {f h : State → ℝ} (hf : Row f) (hh : Row h) (r s : ℝ) :
    Row fun x => max 0 (max (f x + r) (h x + s)) := by
  obtain ⟨k, u, v, hf⟩ := hf
  obtain ⟨l, w, z, hh⟩ := hh
  refine ⟨max 0 (max (k+r) (l+s)), max (u+r) (w+s), max (v+r) (z+s), ?_⟩
  intro x
  dsimp only
  rw [hf, hh]
  simp only [← max_add_add_right, ← max_add_add_left, ← add_assoc]
  simp only [max_assoc, max_comm, max_left_comm]

theorem rows (n : ℕ) :
    Row (fun x => (run E P a g x (n+1)).1) ∧ Row (fun x => (run E P a g x (n+1)).2) := by
  induction n with
  | zero =>
    constructor
    · refine ⟨0, a 0 - P, a 0 - g 0 - E, fun x => ?_⟩
      simp only [run, push, add_sub_assoc]
    · refine ⟨0, a 0 - P, a 0 - g 0, fun x => ?_⟩
      simp only [run, push, add_sub_assoc]
  | succ t ih =>
    constructor
    · simpa only [run, push, add_sub_assoc] using
        next_row ih.1 ih.2 (a (t+1) - P) (a (t+1) - g (t+1) - E)
    · simpa only [run, push, add_sub_assoc] using
        next_row ih.1 ih.2 (a (t+1) - P) (a (t+1) - g (t+1))

/-- For two accounts only, a nonnegative initial state that can return
no higher rules out gains along both loops and the two-edge circuit. -/
theorem twice {F : State → State} (fst : Row fun x => (F x).1)
    (snd : Row fun x => (F x).2) (grow : (0,0) ≤ F (0,0))
    (possible : ∃ x, F x ≤ x) : F (F (F (0,0))) = F (F (0,0)) := by
  obtain ⟨k, u, v, one⟩ := fst
  obtain ⟨l, w, z, two⟩ := snd
  dsimp only at one two
  have mono : ∀ x y, x ≤ y → F x ≤ F y := by
    rintro x y ⟨left, right⟩
    constructor
    · rw [one, one]
      exact max_le_max le_rfl (max_le_max (by linarith) (by linarith))
    · rw [two, two]
      exact max_le_max le_rfl (max_le_max (by linarith) (by linarith))
  obtain ⟨x, h, h'⟩ := possible
  rw [one, max_le_iff, max_le_iff] at h
  rw [two, max_le_iff, max_le_iff] at h'
  obtain ⟨_, hu, hv⟩ := h
  obtain ⟨_, hw, hz⟩ := h'
  let p := F (0,0)
  let q := F p
  have pq : p ≤ q := mono _ _ grow
  have a₁ : k ≤ p.1 := by unfold p; rw [one]; exact le_max_left _ _
  have a₂ : l ≤ p.2 := by unfold p; rw [two]; exact le_max_left _ _
  have b₁ : p.2 + v ≤ q.1 := by unfold q; rw [one]; exact le_trans (le_max_right _ _) (le_max_right _ _)
  have b₂ : p.1 + w ≤ q.2 := by unfold q; rw [two]; exact le_trans (le_max_left _ _) (le_max_right _ _)
  change F q = q
  apply le_antisymm _ (mono _ _ pq)
  constructor
  · rw [one]
    have m : q.2 + v ≤ q.1 := by
      conv_lhs => unfold q; rw [two]
      rw [← max_add_add_right, ← max_add_add_right]
      exact max_le (by linarith) (max_le (by linarith [pq.1]) (by linarith))
    exact max_le (a₁.trans pq.1) (max_le (by linarith) m)
  · rw [two]
    have m : q.1 + w ≤ q.2 := by
      conv_lhs => unfold q; rw [one]
      rw [← max_add_add_right, ← max_add_add_right]
      exact max_le (by linarith) (max_le (by linarith) (by linarith [pq.2]))
    exact max_le (a₂.trans pq.2) (max_le m (by linarith))

/-- Success means a plan can repeat with no missed backlog limit. -/
def Cyclic (n : ℕ) (limit : ℕ → ℝ) : Prop :=
  ∃ x, Plan E P a g n x ∧ x n = x 0 ∧ ∀ t ≤ n, (x t).1 ≤ limit t

/-- Warm up twice from an empty queue and a full store. The third pass must
close exactly and respect every buffer limit. An ever-growing debt fails
even if it is still below every limit after three passes. -/
theorem cycle_iff {n : ℕ} (hE : 0 ≤ E) (data : Inputs P a g n) (limit : ℕ → ℝ) :
    Cyclic E P a g n limit ↔
      let finish := fun x => run E P a g x n
      let warm := finish (finish (0,0))
      finish warm = warm ∧ ∀ t ≤ n, (run E P a g warm t).1 ≤ limit t := by
  let F := fun x => run E P a g x n
  have atEnd : ∀ x, Valid E x → Valid E (F x) :=
    fun x ok => (legal E P a g data ok).1 n le_rfl
  have bot : Valid E (0,0) := ⟨le_rfl, le_rfl, by dsimp; linarith⟩
  have nonneg : ∀ x, Valid E x → (0,0) ≤ x :=
    fun _ h => ⟨h.1, h.1.trans h.2.1⟩
  let warm := F (F (0,0))
  change Cyclic E P a g n limit ↔
    F warm = warm ∧ ∀ t ≤ n, (run E P a g warm t).1 ≤ limit t
  constructor
  · rintro ⟨x, plan, loop, bound⟩
    have below (s : State) (h : s ≤ x 0) : F s ≤ x 0 :=
      (optimal E P a g plan h n le_rfl).trans_eq loop
    have zero := nonneg (x 0) (plan.1 0 (Nat.zero_le n))
    have low : warm ≤ x 0 := below _ (below _ zero)
    refine ⟨?_, fun t ht => (optimal E P a g plan low t ht).1.trans (bound t ht)⟩
    have one : ∃ s, F s ≤ s := ⟨x 0, below _ le_rfl⟩
    have incr := nonneg _ (atEnd _ bot)
    cases n with
    | zero => rfl
    | succ k => exact twice (F := F) (rows E P a g k).1 (rows E P a g k).2 incr one
  · rintro ⟨cycle, bound⟩
    exact ⟨_, legal E P a g data (atEnd _ (atEnd _ bot)), cycle, bound⟩

/-- Averaging input profiles before running the queue weakly understates
mean backlog, even for correlated scenarios. Start every day empty. -/
theorem average_le {ι : Type*} (days : Finset ι) (w : ι → ℝ)
    (ha : ∀ i ∈ days, 0 ≤ w i) (sum : ∑ i ∈ days, w i = 1)
    (jobs power : ι → ℕ → ℝ) (n : ℕ)
    (hE : 0 ≤ E) (data : ∀ i ∈ days, Inputs P (jobs i) (power i) n) :
    (run E P (fun t => ∑ i ∈ days, w i * jobs i t)
      (fun t => ∑ i ∈ days, w i * power i t) (0,E) n).1 ≤
      ∑ i ∈ days, w i * (run E P (jobs i) (power i) (0,E) n).1 := by
  let x := fun i => run E P (jobs i) (power i) (0,E)
  let y := fun t => ((∑ i ∈ days, w i * (x i t).1), (∑ i ∈ days, w i * (x i t).2))
  have ok : ∀ i ∈ days, Plan E P (jobs i) (power i) n (x i) := by
    intro i hi
    apply legal _ _ _ _ (data i hi)
    exact ⟨le_rfl, hE, by simp⟩
  have const (r : ℝ) : ∑ i ∈ days, w i * r = r := by rw [← Finset.sum_mul, sum, one_mul]
  have avg {f h : ι → ℝ} (bound : ∀ i ∈ days, f i ≤ h i) :
      ∑ i ∈ days, w i * f i ≤ ∑ i ∈ days, w i * h i :=
    Finset.sum_le_sum fun i hi => mul_le_mul_of_nonneg_left (bound i hi) (ha i hi)
  have plan : Plan E P (fun t => ∑ i ∈ days, w i * jobs i t)
      (fun t => ∑ i ∈ days, w i * power i t) n y := by
    constructor
    · intro t ht
      have h := fun i hi => (ok i hi).1 t ht
      refine ⟨Finset.sum_nonneg fun i hi => mul_nonneg (ha i hi) (h i hi).1,
        avg (fun i hi => (h i hi).2.1), ?_⟩
      simpa only [mul_add, Finset.sum_add_distrib, const, y] using avg fun i hi => (h i hi).2.2
    · intro t ht
      have h := fun i hi => (ok i hi).2 t ht
      have nonneg := Finset.sum_nonneg (s := days) fun i hi =>
        mul_nonneg (ha i hi) (h i hi).1
      refine ⟨?_, ?_, ?_⟩
      · simpa only [mul_add, mul_sub, Finset.sum_add_distrib, Finset.sum_sub_distrib, y] using nonneg
      · simpa only [mul_add, mul_sub, Finset.sum_add_distrib, Finset.sum_sub_distrib, const, y]
          using avg fun i hi => (h i hi).2.1
      · simpa only [mul_add, mul_sub, Finset.sum_add_distrib, Finset.sum_sub_distrib, y]
          using avg fun i hi => (h i hi).2.2
  have initial : (0,E) = y 0 := by simp [y, x, run, const]
  exact (optimal _ _ _ _ plan (le_of_eq initial) n le_rfl).1

end ResearchLab.JobQueue
