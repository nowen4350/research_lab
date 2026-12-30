import ResearchLab.Economics.TripFraction

/-!
The executable examines increasing X counts. It can stop as soon as the
minimum Y refill violates a cap. The lower endpoint proof rules out any
later feasible count. Ties stay with the earlier plan.
-/
namespace ResearchLab.Trips

instance fits (m : Menu) (o : Order) (z : Plan) : Decidable (feasible m o z) := by
  unfold feasible
  infer_instance

variable (m : Menu) (o : Order)

def valid (s : Option Plan) : Prop := ∀ z, s = some z → feasible m o z
def beats (s : Option Plan) (z : Plan) : Prop := ∃ w, s = some w ∧ bill m w ≤ bill m z

def consider (z : Plan) : Option Plan → Option Plan
  | none => some z
  | some w => if bill m z < bill m w then some z else some w

theorem consider_valid {z : Plan} {s : Option Plan} (hz : feasible m o z) (hs : valid m o s) :
    valid m o (consider m z s) := by
  cases s with
  | none => intro w h; cases h; exact hz
  | some w =>
    simp only [consider]
    split
    · intro v h; cases h; exact hz
    · exact hs

theorem consider_beats (s : Option Plan) (z : Plan) : beats m (consider m z s) z := by
  cases s with
  | none => exact ⟨z, rfl, Nat.le_refl _⟩
  | some w =>
    simp only [consider]
    split
    · exact ⟨z, rfl, Nat.le_refl _⟩
    · exact ⟨w, rfl, by omega⟩

/-- Tail recursion. The scan does not build a list of trial allocations. -/
def scan : Nat → Nat → Option Plan → Option Plan
  | 0, _, s => s
  | k+1, x, s =>
    let z := plan m o x
    if feasible m o z then scan k (x+1) (consider m z s) else s

theorem scan_valid (n x : Nat) {s : Option Plan} (h : valid m o s) :
    valid m o (scan m o n x s) := by
  induction n generalizing x s with
  | zero => exact h
  | succ n ih =>
    simp only [scan]
    split
    · exact ih _ (consider_valid m o (by assumption) h)
    · exact h

theorem scan_keeps (n x : Nat) {s : Option Plan} {z : Plan} (h : beats m s z) :
    beats m (scan m o n x s) z := by
  induction n generalizing x s with
  | zero => exact h
  | succ n ih =>
    simp only [scan]
    split
    · obtain ⟨w, rfl, hw⟩ := h
      apply ih
      simp only [consider]
      split
      · exact ⟨_, rfl, Nat.le_trans (Nat.le_of_lt (by assumption)) hw⟩
      · exact ⟨w, rfl, hw⟩
    · exact h

theorem scan_optimal (n x t : Nat) (s : Option Plan) (left : lower m o ≤ x) (start : x ≤ t)
    (stop : t < x + n) (ht : feasible m o (plan m o t)) :
    beats m (scan m o n x s) (plan m o t) := by
  induction n generalizing x s with
  | zero => omega
  | succ n ih =>
    have hx : feasible m o (plan m o x) := down m o (x := t) (y := fill m o t) ht left start
    simp only [scan, if_pos hx]
    by_cases eq : x = t
    · subst t
      exact scan_keeps m o n _ (consider_beats m s _)
    · exact ih _ _ (by omega) (by omega) (by omega)

theorem certified (p : Nat) (hw : width m p) :
    correct m o (scan m o p (lower m o) none) := by
  let s := scan m o p (lower m o) none
  have ok : valid m o s := scan_valid m o _ _ (fun _ h => by contradiction)
  have win (z : Plan) (hz : feasible m o z) : beats m s z := by
    obtain ⟨t, lo, hi, hf, hb⟩ := window m o hw z hz
    obtain ⟨w, h, le⟩ := scan_optimal m o p _ t none (Nat.le_refl _) lo hi hf
    exact ⟨w, h, Nat.le_trans le hb⟩
  change correct m o s
  cases eq : s with
  | none =>
    intro z hz
    obtain ⟨w, he, _⟩ := win z hz
    rw [eq] at he
    contradiction
  | some v =>
    refine ⟨ok v eq, ?_⟩
    intro z hz
    obtain ⟨w, he, le⟩ := win z hz
    rw [eq] at he
    cases he
    exact le

/-- The type lives in TripSpec and does not prescribe a solution method. -/
def solve : Planner := fun menu order =>
  let p := findWidth menu
  ⟨scan menu order p.val (lower menu order) none, certified menu order p.val p.property.1⟩

end ResearchLab.Trips
