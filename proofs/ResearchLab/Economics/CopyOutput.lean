import ResearchLab.Economics.CopyDeadline

/-! Count batches delivered by a deadline. Each line can deliver one batch
or launch a copy per round. A launch in round t becomes productive at the
start of round t + 1 + wait. Kits can be stored. No lines retire.
cap n counts all outside kits on hand or consumed through n rounds.
c n counts launches during the first n rounds. Both omit the initial lines. -/

namespace ResearchLab.CopyOutput

structure Feasible (seed wait : ℕ) (cap c : ℕ → ℕ) : Prop where
  zero : c 0 = 0
  grows : Monotone c
  kits : ∀ n, c n ≤ cap n
  work : ∀ n, c (n+1) ≤ c n + seed + c (n - wait)

def early (seed wait : ℕ) (cap : ℕ → ℕ) : ℕ → ℕ
  | 0 => 0
  | n+1 => min (cap (n+1)) (early seed wait cap n + seed + early seed wait cap (n - wait))
termination_by n => n
decreasing_by all_goals omega

def batches (seed wait : ℕ) (c : ℕ → ℕ) : ℕ → ℕ
  | 0 => 0
  | n+1 => batches seed wait c n + (seed + c (n - wait) - (c (n+1) - c n))

def area (c : ℕ → ℕ) : ℕ → ℕ
  | 0 => 0
  | n+1 => area c n + c (n+1)

def stopAt (c : ℕ → ℕ) (k n : ℕ) := c (min n k)

def limit (seed wait : ℕ) (cap : ℕ → ℕ) (t : ℕ) :=
  t * seed + area (early seed wait cap) (t - wait - 2)

variable {seed wait : ℕ} {cap c : ℕ → ℕ}

theorem early_feasible (seed wait : ℕ) (hm : Monotone cap) :
    Feasible seed wait cap (early seed wait cap) := by
  have kits : ∀ n, early seed wait cap n ≤ cap n := by
    intro n
    cases n with
    | zero => rw [early]; omega
    | succ n => rw [early]; exact min_le_left _ _
  refine ⟨by rw [early], ?_, kits, ?_⟩
  · apply monotone_nat_of_le_succ
    intro n
    have h := (kits n).trans (hm (Nat.le_succ n))
    rw [early.eq_2]
    exact le_min h (by omega)
  · intro n
    rw [early.eq_2]
    exact min_le_right _ _

theorem dominates (hc : Feasible seed wait cap c) (n : ℕ) :
    c n ≤ early seed wait cap n := by
  induction n using Nat.strong_induction_on with
  | h n ih =>
    cases n with
    | zero => rw [hc.zero, early]
    | succ n =>
      have a := ih n (by omega)
      have b := ih (n-wait) (by omega)
      have e := hc.work n
      rw [early.eq_2]
      exact le_min (hc.kits _) (by omega)

theorem stopped (hc : Feasible seed wait cap c) (k : ℕ) :
    Feasible seed wait cap (stopAt c k) := by
  refine ⟨by simp [stopAt,hc.zero], ?_, ?_, ?_⟩
  · intro i j h
    exact hc.grows (show min i k ≤ min j k by omega)
  · intro n
    exact (hc.grows (min_le_left n k)).trans (hc.kits n)
  · intro n
    by_cases h : n < k
    · simpa only [stopAt, min_eq_left (show n+1 ≤ k by omega),
        min_eq_left (show n ≤ k by omega), min_eq_left (show n-wait ≤ k by omega)] using hc.work n
    · simp only [stopAt, min_eq_right (show k ≤ n+1 by omega),
        min_eq_right (show k ≤ n by omega)]
      omega

/-- A launch costs one batch. Each mature copy supplies another batch per round. -/
theorem balance (hc : Feasible seed wait cap c) (t : ℕ) :
    batches seed wait c t + c t = t * seed + area c (t - wait - 1) := by
  induction t with
  | zero => simp [batches, area, hc.zero]
  | succ t ih =>
    have m : c t ≤ c (t+1) := hc.grows (Nat.le_succ t)
    have w := hc.work t
    have p : c (t+1) - c t ≤ seed + c (t-wait) := by omega
    have paid := Nat.sub_add_cancel p
    rw [batches, Nat.succ_mul]
    change batches seed wait c t + _ + c (t+1) = _
    by_cases h : t ≤ wait
    · have z : c (t-wait) = 0 := by rw [show t-wait = 0 by omega, hc.zero]
      rw [show t+1-wait-1 = t-wait-1 by omega]
      omega
    · rw [show t+1-wait-1 = (t-wait-1)+1 by omega,area,
        show t-wait-1+1 = t-wait by omega]
      omega

private theorem area_le {a b : ℕ → ℕ} (n : ℕ) (h : ∀ j ≤ n, a j ≤ b j) :
    area a n ≤ area b n := by
  induction n with
  | zero => exact le_rfl
  | succ n ih =>
    exact Nat.add_le_add (ih fun j hj => h j (by omega)) (h _ le_rfl)

/-- Final launches can only break even or lose output. -/
theorem ceiling (hc : Feasible seed wait cap c) (t : ℕ) :
    batches seed wait c t ≤ limit seed wait cap t := by
  have b := balance hc t
  have h := area_le (a:=c) (b:=early seed wait cap) (t-wait-2) (fun j _ => dominates hc j)
  have m := hc.grows (show t-wait-1 ≤ t by omega)
  unfold limit
  by_cases small : t ≤ wait+1
  · rw [show t-wait-1 = 0 by omega, area] at b
    omega
  · have a : area c (t-wait-1) = area c (t-wait-2) + c (t-wait-1) := by
      conv => lhs; rw [show t-wait-1 = (t-wait-2)+1 by omega, area]
      rw [show t-wait-2+1 = t-wait-1 by omega]
    omega

/-- Use every feasible launch in the first t - wait - 2 rounds, then switch to output. -/
theorem attain (seed wait : ℕ) (hm : Monotone cap) (t : ℕ) :
    ∃ run, Feasible seed wait cap run ∧ batches seed wait run t = limit seed wait cap t := by
  let k := t-wait-2
  let g := early seed wait cap
  let run := stopAt g k
  have ok : Feasible seed wait cap run := stopped (early_feasible seed wait hm) k
  refine ⟨run,ok,?_⟩
  have eq : area run k = area g k := by
    have agree : ∀ j ≤ k, run j = g j := by
      intro j hj
      simp [run,stopAt,min_eq_left hj]
    exact Nat.le_antisymm (area_le _ fun j hj => (agree j hj).le)
      (area_le _ fun j hj => (agree j hj).ge)
  have b := balance ok t
  change batches seed wait run t = t * seed + area g k
  rw [← eq]
  by_cases small : t ≤ wait+1
  · have z : k = 0 := by unfold k; omega
    have q : run t = 0 := by simp [run,stopAt,z,g,early]
    rw [show t-wait-1 = 0 by omega] at b
    rw [z]
    omega
  · have q : run t = run (k+1) := by
      simp [run,stopAt,min_eq_right (show k ≤ t by unfold k; omega)]
    rw [show t-wait-1 = k+1 by unfold k; omega,area] at b
    omega

end ResearchLab.CopyOutput
