import ResearchLab.Information.JointMove
import Mathlib.Tactic.Ring

/-!
A delivery is worth one if it arrives by the deadline, zero otherwise.
The buyer chooses a line and a competing allocator leaves one line available.
Only a match can deliver. Conditional on the previous failed rounds the two
fresh choices are independent. Both choices enter history after a failure.
-/
namespace ResearchLab.Retry

open JointMove

abbrev History := List (Bool × Bool)
abbrev Strategy := History → Chance
abbrev Rates := History → Bool → Chance

def curve (r : Chance) (n : ℕ) : ℚ := 1 - (1 - r.p) ^ n

theorem curve_cap (r : Chance) (n : ℕ) : curve r n ≤ 1 := by
  exact sub_le_self _ (pow_nonneg (sub_nonneg.mpr r.hi) n)

/-- Probability of delivery in the next round given continued failure. -/
def now (a : Bool → Chance) (p q : Chance) : ℚ :=
  mix q (p.p * (a true).p) ((1 - p.p) * (a false).p)

def step (a : Bool → Chance) (p q : Chance) (w : Bool → Bool → ℚ) : ℚ :=
  let pay := fun (i j : Bool) => if i = j then mix (a i) 1 (w i j) else w i j
  mix p (mix q (pay true true) (pay true false))
        (mix q (pay false true) (pay false false))

theorem step_mono (a : Bool → Chance) (p q : Chance)
    {v w : Bool → Bool → ℚ} (h : ∀ i j, v i j ≤ w i j) : step a p q v ≤ step a p q w := by
  simp only [step, if_true, Bool.true_eq_false, Bool.false_eq_true, if_false]
  apply mix_mono
  · exact mix_mono _ (mix_mono _ (le_refl _) (h _ _)) (h _ _)
  · exact mix_mono _ (h _ _) (mix_mono _ (le_refl _) (h _ _))

theorem same_tail (a : Bool → Chance) (p q : Chance) (x : ℚ) :
    step a p q (fun _ _ => x) = x + (1-x) * now a p q := by
  simp [step, now, mix]
  ring

def play (a : Rates) (p q : Strategy) : ℕ → History → ℚ
  | 0, _ => 0
  | n+1, h => step (a h) (p h) (q h) fun i j => play a p q n ((i,j) :: h)

/-- Check a local floor for any history to get a global deadline guarantee.
There is no assumption of a constant delivery rate across rounds. -/
theorem floor (a : Rates) (p q : Strategy) (r : Chance)
    (ok : ∀ h, r.p ≤ now (a h) (p h) (q h)) (n : ℕ) (h : History) :
    curve r n ≤ play a p q n h := by
  induction n generalizing h with
  | zero => simp [curve,play]
  | succ n ih =>
    rw [play]
    refine le_trans ?_ (step_mono _ _ _ (v := fun _ _ => curve r n)
      (fun i j => ih ((i,j) :: h)))
    rw [same_tail]
    have H := mul_le_mul_of_nonneg_left (ok h) (sub_nonneg.mpr (curve_cap r n))
    unfold curve at *
    rw [pow_succ]
    linarith

theorem ceiling (a : Rates) (p q : Strategy) (r : Chance)
    (ok : ∀ h, now (a h) (p h) (q h) ≤ r.p) (n : ℕ) (h : History) :
    play a p q n h ≤ curve r n := by
  induction n generalizing h with
  | zero => simp [curve,play]
  | succ n ih =>
    rw [play]
    refine le_trans (step_mono _ _ _ (w := fun _ _ => curve r n)
      (fun i j => ih ((i,j) :: h))) ?_
    rw [same_tail]
    have H := mul_le_mul_of_nonneg_left (ok h) (sub_nonneg.mpr (curve_cap r n))
    unfold curve at *
    rw [pow_succ]
    linarith

/-- A ratio guarantee compares values, not probabilities that a proof is right.
L and U may come from different, separately constructed policies. -/
theorem relative (a b : Rates) (p q u v : Strategy) (lo hi : Chance)
    (f : ∀ h, lo.p ≤ now (a h) (p h) (q h))
    (c : ∀ h, now (b h) (u h) (v h) ≤ hi.p) (n : ℕ) (h : History)
    (t : ℚ) (ht : 0 ≤ t) (sufficient : t * curve hi n ≤ curve lo n) :
    t * play b u v n h ≤ play a p q n h :=
  (mul_le_mul_of_nonneg_left (ceiling b u v hi c n h) ht).trans
    (sufficient.trans (floor a p q lo f n h))

/-- A common disruption can scale both conditional success rates. -/
def thin (k x : Chance) : Chance :=
  ⟨k.p * x.p, mul_nonneg k.lo x.lo, by
    exact (mul_le_of_le_one_right k.lo x.hi).trans k.hi⟩

def scaled (k : Chance) (a : Rates) : Rates := fun h i => thin k (a h i)

theorem scaled_now (k : Chance) (a : Rates) (h : History) (p q : Chance) :
    now (scaled k a h) p q = k.p * now (a h) p q := by
  unfold scaled now thin mix
  dsimp
  ring

/-- If the allocator can predict a deterministic selection from public history,
it can always leave the other line. -/
def opposite (p : Strategy) : Strategy := fun h =>
  ⟨1 - (p h).p, sub_nonneg.mpr (p h).hi, sub_le_self _ (p h).lo⟩

theorem predictable (a : Rates) (p : Strategy)
    (pureMove : ∀ h, (p h).p = 0 ∨ (p h).p = 1) (n : ℕ) (h : History) :
    play a p (opposite p) n h = 0 := by
  let zero : Chance := ⟨0, le_rfl, by norm_num⟩
  have H (t : History) : now (a t) (p t) (opposite p t) = zero.p := by
    rcases pureMove t with ht | ht <;> simp [now, opposite, mix, ht, zero]
  have e := le_antisymm (ceiling a p _ zero (fun t => (H t).le) n h)
    (floor a p _ zero (fun t => (H t).ge) n h)
  simpa [curve, zero] using e

end ResearchLab.Retry
