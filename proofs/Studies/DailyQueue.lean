import ResearchLab.Economics.QueueDecision
import Mathlib.Tactic.NormNum

namespace Studies.DailyQueue

open ResearchLab.JobQueue ResearchLab.QueueDecision

/-- Each day starts with zero charge and four hours of empty space. At a
penalty of at least 24, the first rate weakly dominates every larger one. -/
theorem full_day (a g : ℕ → ℝ) (price q : ℝ) (large : 24 ≤ price) (rate : 1 ≤ q) :
    (run 4 1 a g (0,4) 24).1 ≤ (run 4 q a g (0,4) 24).1 + price * (q-1) := by
  have h := (rate_bound 24 4 a g (0,4) 1 q rate).1
  norm_num at h
  exact h.trans (add_le_add_right (mul_le_mul_of_nonneg_right large (sub_nonneg.mpr rate)) _)

/-- Weighted mean bound when the proxy chose p over q at the study penalty.
This is a comparison on one cell of training pairs, with arbitrary weights. -/
theorem six {ι : Type*} (days : Finset ι) (w : ι → ℝ)
    (a g : ι → ℕ → ℝ) (p q : ℝ) (nonneg : ∀ i ∈ days, 0 ≤ w i)
    (mass : ∑ i ∈ days, w i = 1)
    (data : ∀ i ∈ days, Inputs q (a i) (g i) 24)
    (pick : proxy days w a g 24 4 p + 6*(p-1) ≤ proxy days w a g 24 4 q + 6*(q-1)) :
    risk days w a g 24 4 p + 6*(p-1) - (risk days w a g 24 4 q + 6*(q-1)) ≤
    risk days w a g 24 4 p - proxy days w a g 24 4 p :=
  training_bound days w a g 24 4 p q (fun r => 6*(r-1)) nonneg mass (by norm_num) data pick

/-- A single hour, constant supply four. Rate one is the baseline. -/
def miss (a p : ℝ) : ℝ :=
  (run 0 p (fun _ => a) (fun _ => 4) (0,0) 1).1

noncomputable def paired (p : ℝ) : ℝ := (miss 0 p + miss 4 p) / 2

/-- Two equiprobable training loads, zero and four. Test load four.
The paired simulation wins on squared error at rate one, chooses rate
one, and incurs greater realized cost to the other rule's choice of two. -/
theorem reversal :
    (paired 1 - miss 4 1)^2 < (miss 2 1 - miss 4 1)^2 ∧
    paired 1 < paired 2 + 3/4 ∧
    miss 2 2 + 3/4 < miss 2 1 ∧ miss 4 2 + 3/4 < miss 4 1 := by
  norm_num [paired, miss, run, push, max_def]

/-- Check the aggregate energy counterfactual with finite bounds. -/
theorem totals (a g : ℕ → ℝ) (nn : ∀ t < 24, 0 ≤ a t ∧ 0 ≤ g t) :
    let jobs := ∑ t ∈ Finset.range 24, a t
    let energy := ∑ t ∈ Finset.range 24, g t
    (run energy jobs a g (0,energy) 24).1 = max 0 (jobs - energy) :=
  congrArg Prod.fst (relaxed 24 _ a g _ nn le_rfl le_rfl)

/-- A two-slot batch. Supply (2,0). Work (t,2−t). Both end immediately
after the second slot. Start with an empty battery. -/
def batch (t E P : ℝ) : ℝ :=
  (run E P (fun i => if i = 0 then t else 2-t)
    (fun i => if i = 0 then 2 else 0) (0,E) 2).1

/-- Joint reduction in unfinished work minus the two separate reductions.
Moving the work across a single slot can reverse the sign. -/
theorem interaction :
    batch 0 0 2 + batch 0 2 1 - batch 0 0 1 - batch 0 2 2 = 1 ∧
    batch 2 0 2 + batch 2 2 1 - batch 2 0 1 - batch 2 2 2 = -1 := by
  norm_num [batch, run, push, max_def]

end Studies.DailyQueue
