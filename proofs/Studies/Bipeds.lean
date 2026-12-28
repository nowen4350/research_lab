import ResearchLab.Economics.CopyDeadline
import ResearchLab.Economics.Flow

/-! Annual accepted bipedal robots in one user market. A ceiling on annual
additions is supplied separately for every year, including the seed year.
No carry-in is counted. An accepted cohort serves for exactly life years. -/
namespace Studies.Bipeds
open ResearchLab.CopyDeadline ResearchLab.Flow

def live (run : Nat → Nat) (years life : Nat) :=
  total (fun i => run (years - life + 1 + i)) (min years life)

def possible (cap : Nat → Nat) (years life target : Nat) :=
  ∃ run : Nat → Nat, (∀ t, run t ≤ cap t) ∧ (∀ t, run (t+1) ≤ run t * 2) ∧
    target ≤ live run years life

theorem live_mono {a b : Nat → Nat} (h : ∀ t, a t ≤ b t) (years life : Nat) :
    live a years life ≤ live b years life := by
  unfold live
  generalize min years life = n
  induction n with
  | zero => simp [total]
  | succ n ih => exact Nat.add_le_add ih (h _)

/-- Every legal ramp is dominated in each year by the same attaining path.
The result allows the annual limits to fall, including all the way to zero. -/
theorem possible_iff (cap : Nat → Nat) (years life target : Nat) :
    possible cap years life target ↔ target ≤ live (installed cap) years life := by
  constructor
  · rintro ⟨run, hcap, hstep, h⟩
    exact h.trans (live_mono (optimal hcap hstep) years life)
  · intro h
    refine ⟨installed cap, limited cap, ?_, h⟩
    intro t
    rw [installed]
    exact min_le_left _ _

def budget (seed peak t : Nat) := if t = 0 then seed else peak

theorem more_seed {a b : Nat} (h : a ≤ b) (peak years life target : Nat)
    (ok : possible (budget a peak) years life target) :
    possible (budget b peak) years life target := by
  obtain ⟨r, hcap, hs, ht⟩ := ok
  refine ⟨r, fun t => (hcap t).trans ?_, hs, ht⟩
  unfold budget
  split <;> omega

/-- Exact 2030 deadline under the stated eleven-million annual scenario.
Only entrants in 2031 through 2040 count at the end of 2040. -/
theorem checkpoint (seed : Nat) :
    possible (budget seed 11000000) 10 10 100000000 ↔ 2000000 ≤ seed := by
  constructor
  · intro h
    by_contra low
    have fail : ¬ possible (budget 1999999 11000000) 10 10 100000000 := by
      rw [possible_iff]
      decide
    exact fail (more_seed (by omega) _ _ _ _ h)
  · intro h
    apply more_seed h
    rw [possible_iff]
    decide

end Studies.Bipeds
