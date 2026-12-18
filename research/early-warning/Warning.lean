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

-- Among n - m other units, up to k may change. A net change z needs
-- at least |z| flips, and exactly that many suffice when the totals fit.
theorem feasible_flips (units prior k z : Int) (hp : 0 ≤ prior ∧ prior ≤ units) :
    (∃ gains losses : Int, 0 ≤ gains ∧ gains ≤ units - prior ∧ 0 ≤ losses ∧
       losses ≤ prior ∧ gains + losses ≤ k ∧ z = gains - losses) ↔
    -k ≤ z ∧ z ≤ k ∧ 0 ≤ prior + z ∧ prior + z ≤ units := by
  constructor
  · rintro ⟨g, l, hg, hg', hl, hl', hk, hz⟩
    omega
  · intro h
    refine ⟨max 0 z, max 0 (-z), ?_⟩
    omega

def linkedSpill (n s m k x d : Int) : Prop :=
  ∃ y z : Int, 0 ≤ y ∧ y ≤ m ∧ -k ≤ z ∧ z ≤ k ∧
    0 ≤ s - x + z ∧ s - x + z ≤ n - m ∧ d = y - x + z

def spill (n s m k d : Int) : Prop :=
  ∃ x : Int, 0 ≤ x ∧ x ≤ m ∧ 0 ≤ s - x ∧ s - x ≤ n - m ∧ linkedSpill n s m k x d

theorem linked_spill_range (n s m k x d : Int)
    (hx : 0 ≤ x ∧ x ≤ m ∧ 0 ≤ s - x ∧ s - x ≤ n - m) (hk : 0 ≤ k) :
    linkedSpill n s m k x d ↔
      -x - min k (s - x) ≤ d ∧ d ≤ m - x + min k (n - m - (s - x)) := by
  constructor
  · rintro ⟨y, z, hy, hym, hzk, hkz, hz, hzn, hd⟩
    omega
  · intro hd
    let y := max 0 (min m (d + x))
    refine ⟨y, d + x - y, ?_⟩
    dsimp [y]
    omega

theorem spill_range (n s m k d : Int)
    (hs : 0 ≤ s ∧ s ≤ n) (hm : 0 ≤ m ∧ m ≤ n) (hk : 0 ≤ k) :
    spill n s m k d ↔ -min (m + k) s ≤ d ∧ d ≤ min (m + k) (n - s) := by
  constructor
  · rintro ⟨x, hx, hxm, hu, hun, y, z, hy, hym, hzk, hkz, hz, hzn, hd⟩
    omega
  · intro hd
    let x := max 0 (max (s + m - n) (min m (-d)))
    have hx : 0 ≤ x ∧ x ≤ m ∧ 0 ≤ s - x ∧ s - x ≤ n - m := by dsimp [x]; omega
    refine ⟨x, hx.1, hx.2.1, hx.2.2.1, hx.2.2.2, ?_⟩
    rw [linked_spill_range n s m k x d hx hk]
    dsimp [x]
    omega

theorem spill_zero (n s m d : Int) (hs : 0 ≤ s ∧ s ≤ n) (hm : 0 ≤ m ∧ m ≤ n) :
    spill n s m 0 d ↔ possible n s m d := by
  rw [spill_range n s m 0 d hs hm (by omega), sharp n s m d hs hm]
  simp

-- One vehicle, t unit jobs followed by one job taking l time units.
-- All are due at t. Move the last job ahead of r other jobs.
theorem displaced (t l r : Int) :
    t - ((t - r) + max 0 (r - l)) = min r l := by omega

def vehicle (t l k d : Int) (requireSave : Bool) : Prop :=
  ∃ r : Int, 0 ≤ r ∧ r ≤ t ∧ min r l ≤ k ∧
    (requireSave = false ∨ r = 0 ∨ l ≤ r) ∧
    d = (if l ≤ r then 1 else 0) - min r l

theorem vehicle_range (t l k d : Int) (hl : 1 ≤ l ∧ l ≤ t) :
    vehicle t l k d false ↔ -min k (l - 1) ≤ d ∧ d ≤ 0 := by
  constructor
  · rintro ⟨r, hr, hrt, hrk, _, hd⟩
    split at hd <;> omega
  · intro hd
    refine ⟨-d, by omega, by omega, by omega, Or.inl rfl, ?_⟩
    split <;> omega

theorem vehicle_priority (t l k d : Int) (hl : 1 ≤ l ∧ l ≤ t) (hk : 0 ≤ k) :
    vehicle t l k d true ↔ d = 0 ∨ (l ≤ k ∧ d = 1 - l) := by
  constructor
  · rintro ⟨r, hr, hrt, hrk, hsave, hd⟩
    simp at hsave
    split at hd <;> omega
  · rintro (h | h)
    · refine ⟨0, by omega, by omega, by omega, Or.inr (Or.inl rfl), ?_⟩
      split <;> omega
    · refine ⟨l, by omega, by omega, by omega, Or.inr (Or.inr (by omega)), ?_⟩
      split <;> omega

example : vehicle 3 3 3 (-2) true ∧ ¬possible 4 3 1 (-2) := by
  rw [vehicle_priority 3 3 3 (-2) (by omega) (by omega), sharp 4 3 1 (-2) (by omega) (by omega)]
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
#print axioms feasible_flips
#print axioms linked_spill_range
#print axioms spill_range
#print axioms spill_zero
#print axioms displaced
#print axioms vehicle_range
#print axioms vehicle_priority
end Warning
