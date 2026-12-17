import Std.Tactic

/- A warning time and an outcome time are different observables.
   The population model below uses integers for counts and differences.
   These are arithmetic results under stated assumptions, not clinical estimates. -/
namespace Warning

theorem earlier_clock (alert scan endpoint : Int)
    (h₁ : alert ≤ scan) (h₂ : scan ≤ endpoint) :
    0 ≤ scan - alert ∧ 0 ≤ endpoint - scan ∧ (endpoint - alert) - (endpoint - scan) = scan - alert := by
  omega

-- n total, s successes under usual practice, m would trigger a change.
-- x of those m succeed under usual practice, y under the alternative.
-- All n - m other units retain their outcome under either policy.
def possible (n s m d : Int) : Prop :=
  ∃ x y : Int, 0 ≤ x ∧ x ≤ s ∧ x ≤ m ∧ s - x ≤ n - m ∧
    0 ≤ y ∧ y ≤ m ∧ (s - x + y) - s = d

-- Every integer between the bounds has a witness. No statement about its probability.
theorem sharp (n s m d : Int) (hs : 0 ≤ s ∧ s ≤ n) (hm : 0 ≤ m ∧ m ≤ n) :
    possible n s m d ↔ -min m s ≤ d ∧ d ≤ min m (n - s) := by
  constructor
  · rintro ⟨x, y, hx, hxs, hxm, hrest, hy, hym, heffect⟩
    omega
  · intro hd
    let x := max 0 (max (s + m - n) (-d))
    refine ⟨x, x + d, ?_⟩
    dsimp [x]
    omega

-- If linkage reveals the usual outcome among the triggered units, the
-- possible change can still include harm, no effect and benefit.
theorem known_overlap (m x d : Int) :
    (∃ y : Int, 0 ≤ y ∧ y ≤ m ∧ y - x = d) ↔ -x ≤ d ∧ d ≤ m - x := by
  constructor
  · rintro ⟨y, hy, hy', hd⟩
    omega
  · intro hd
    exact ⟨x + d, by omega, by omega, by omega⟩

example : possible 10 7 4 (-4) := (sharp 10 7 4 (-4) (by omega) (by omega)).mpr (by omega)
example : possible 10 7 4 3 := (sharp 10 7 4 3 (by omega) (by omega)).mpr (by omega)
example : ¬possible 10 7 4 4 := by
  rw [sharp 10 7 4 4 (by omega) (by omega)]
  omega

-- Each slot is the smaller of the two counts in one mutually exclusive
-- category. A shared member must have the same category in both reports.
def reuse : List Nat → Nat → Prop
  | [], n => n = 0
  | cap :: rest, n => ∃ k r, k ≤ cap ∧ reuse rest r ∧ n = k + r

-- This characterizes consistency with the category totals alone.
theorem reuse_iff (caps : List Nat) (n : Nat) :
    reuse caps n ↔ n ≤ caps.sum := by
  induction caps generalizing n with
  | nil => simp [reuse]
  | cons cap rest ih =>
    simp only [reuse, List.sum_cons, ih]
    constructor
    · rintro ⟨k, r, hk, hr, heq⟩
      omega
    · intro h
      exact ⟨min n cap, n - cap, by omega, by omega, by omega⟩

-- Intrahepatic, extrahepatic, gallbladder, ampullary.
example : ¬reuse [min 74 0, min 35 89, min 30 0, min 28 0] 53 := by
  rw [reuse_iff]
  decide
example : reuse [min 74 24, min 35 12, min 30 12, min 28 8] 53 := by
  rw [reuse_iff]
  decide

#print axioms reuse_iff
#print axioms sharp
#print axioms earlier_clock
#print axioms known_overlap
end Warning
