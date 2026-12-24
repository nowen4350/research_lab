import Mathlib.Data.Finset.Lattice.Fold
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! A dated observation of a cumulative count may itself have an uncertain date.
No interpolation is imposed. A single trajectory must explain all observations. -/

namespace ResearchLab.Completion

structure Record where
  first : Nat
  last : Nat
  count : Nat

variable {ι : Type*} (s : Finset ι) (r : ι → Record)

/-- For sufficiency, windows for strictly different counts are ordered.
Repeated counts may have intersecting date windows. -/
def Ordered (n : Nat) : Prop :=
  (∀ i ∈ s, (r i).first ≤ (r i).last ∧ (r i).count ≤ n) ∧
  (∀ i ∈ s, ∀ j ∈ s, (r i).count < (r j).count → (r i).last < (r j).first)

def Fits (n d x : Nat) : Prop :=
  ∃ f : Nat → Nat, Monotone f ∧ (∀ t, f t ≤ n) ∧ f d = x ∧
    ∀ i ∈ s, ∃ t, (r i).first ≤ t ∧ t ≤ (r i).last ∧ f t = (r i).count

def Between (n d x : Nat) : Prop :=
  x ≤ n ∧ ∀ i ∈ s, ((r i).last ≤ d → (r i).count ≤ x) ∧
    (d ≤ (r i).first → x ≤ (r i).count)

/-- Every feasible history obeys the two one-sided bounds.
Necessity does not require separated observation windows. -/
theorem necessary (n d x : Nat) (h : Fits s r n d x) : Between s r n d x := by
  obtain ⟨f,inc,cap,rfl,obs⟩ := h
  refine ⟨cap d, fun i hi => ?_⟩
  obtain ⟨t,l,u,e⟩ := obs i hi
  rw [← e]
  exact ⟨fun a => inc (u.trans a),fun b => inc (b.trans l)⟩

/-- Put a low observation as early as possible, a high one as late as possible. -/
def stamp (x : Nat) (v : Record) : Nat :=
  if v.count ≤ x then v.first else v.last

def remembered (x t : Nat) (i : ι) : Nat :=
  if stamp x (r i) ≤ t then (r i).count else 0

def history (d x t : Nat) : Nat :=
  max (if d ≤ t then x else 0) (s.sup (remembered r x t))

theorem increases (d x : Nat) : Monotone (history s r d x) := by
  intro t u le
  unfold history
  apply max_le_max
  · split_ifs <;> omega
  · refine Finset.sup_le fun i hi => le_trans ?_ (Finset.le_sup (f := remembered r x u) hi)
    unfold remembered
    split_ifs <;> omega

theorem attain (n d x : Nat) (rows : Ordered s r n) (h : Between s r n d x) :
    Fits s r n d x := by
  have times (i : ι) (hi : i ∈ s) :
      (r i).first ≤ stamp x (r i) ∧ stamp x (r i) ≤ (r i).last ∧
      (stamp x (r i) ≤ d → (r i).count ≤ x) ∧ (d ≤ stamp x (r i) → x ≤ (r i).count) := by
    obtain ⟨l,u⟩ := h.2 i hi
    have le := (rows.1 i hi).1
    unfold stamp
    split_ifs <;> omega
  refine ⟨history s r d x,increases s r d x,?_,?_,?_⟩
  · intro t
    unfold history
    refine max_le ?_ (Finset.sup_le fun i hi => ?_)
    · split
      exacts [h.1,Nat.zero_le _]
    · unfold remembered
      split
      exacts [(rows.1 i hi).2,Nat.zero_le _]
  · unfold history
    rw [if_pos le_rfl]
    apply max_eq_left
    refine Finset.sup_le fun i hi => ?_
    unfold remembered
    split
    · exact (times i hi).2.2.1 ‹_›
    · exact Nat.zero_le _
  · intro i hi
    obtain ⟨l,u,_,atD⟩ := times i hi
    refine ⟨stamp x (r i),l,u,le_antisymm ?_ ?_⟩
    · unfold history
      refine max_le ?_ (Finset.sup_le fun j hj => ?_)
      · split
        · exact atD ‹_›
        · exact Nat.zero_le _
      · unfold remembered
        split
        · by_contra! gt
          have sep := rows.2 i hi j hj gt
          have lo := (times j hj).1
          omega
        · exact Nat.zero_le _
    · refine le_trans ?_ (le_max_right _ _)
      refine le_trans ?_ (Finset.le_sup (f := remembered r x (stamp x (r i))) hi)
      simp [remembered]

theorem feasible_iff (n d x : Nat) (rows : Ordered s r n) :
    Fits s r n d x ↔ Between s r n d x :=
  ⟨necessary s r n d x, attain s r n d x rows⟩

/-- Counts known finished and known unfinished at the requested deadline. -/
def already (d : Nat) : Nat :=
  s.sup fun i => if (r i).last ≤ d then (r i).count else 0

def pending (n d : Nat) : Nat :=
  s.sup fun i => if d ≤ (r i).first then n - (r i).count else 0

theorem endpoints (n d x : Nat) :
    Between s r n d x ↔ already s r d ≤ x ∧ x + pending s r n d ≤ n := by
  constructor
  · rintro ⟨cap,h⟩
    constructor
    · refine Finset.sup_le fun i hi => ?_
      split
      · exact (h i hi).1 ‹_›
      · exact Nat.zero_le _
    · suffices pending s r n d ≤ n-x by omega
      refine Finset.sup_le fun i hi => ?_
      split
      · have l := (h i hi).2 ‹_›
        omega
      · exact Nat.zero_le _
  · rintro ⟨lo,hi⟩
    refine ⟨by omega, fun i h => ?_⟩
    unfold already at lo
    unfold pending at hi
    constructor
    · intro t
      have b := (Finset.sup_le_iff.mp lo) i h
      simpa [t] using b
    · intro t
      have b := Finset.le_sup (s := s)
        (f := fun j => if d ≤ (r j).first then n - (r j).count else 0) h
      rw [if_pos t] at b
      omega

theorem sharp (n d x : Nat) (rows : Ordered s r n) :
    Fits s r n d x ↔ already s r d ≤ x ∧ x + pending s r n d ≤ n :=
  (feasible_iff s r n d x rows).trans (endpoints s r n d x)

/-- A strict advantage of more than a/b in cumulative shares. Comparison
by cross multiplication requires positive denominators for interpretation. -/
def Leads (a b n m x y : Nat) : Prop :=
  b * (y * n) + a * (n * m) < b * (x * m)

theorem easier (a b n m x y u v : Nat) (hu : x ≤ u) (hv : v ≤ y)
    (h : Leads a b n m x y) : Leads a b n m u v := by
  exact lt_of_le_of_lt (Nat.add_le_add_right (Nat.mul_le_mul_left b (Nat.mul_le_mul_right n hv)) _)
    (lt_of_lt_of_le h (Nat.mul_le_mul_left b (Nat.mul_le_mul_right m hu)))

/-- No independence of probabilities is needed. The admissible histories
of the two campaigns can be combined freely. -/
theorem every {κ : Type*} (u : Finset κ) (q : κ → Record) (a b n m d e : Nat)
    (left : Ordered s r n) (right : Ordered u q m)
    (hl : already s r d + pending s r n d ≤ n)
    (hr : already u q e + pending u q m e ≤ m) :
    (∀ x y, Fits s r n d x → Fits u q m e y → Leads a b n m x y) ↔
      Leads a b n m (already s r d) (m - pending u q m e) := by
  constructor
  · intro h
    exact h _ _ ((sharp s r n d _ left).mpr ⟨le_rfl,hl⟩)
      ((sharp u q m e _ right).mpr ⟨by omega,by omega⟩)
  · intro h x y hx hy
    have upper := ((sharp u q m e _ right).mp hy).2
    exact easier a b n m _ _ _ _ ((sharp s r n d _ left).mp hx).1 (by omega) h

theorem possible {κ : Type*} (u : Finset κ) (q : κ → Record) (a b n m d e : Nat)
    (left : Ordered s r n) (right : Ordered u q m)
    (hl : already s r d + pending s r n d ≤ n)
    (hr : already u q e + pending u q m e ≤ m) :
    (∃ x y, Fits s r n d x ∧ Fits u q m e y ∧ Leads a b n m x y) ↔
      Leads a b n m (n - pending s r n d) (already u q e) := by
  constructor
  · rintro ⟨x,y,hx,hy,h⟩
    have upper := ((sharp s r n d _ left).mp hx).2
    exact easier a b n m x y _ _ (by omega) ((sharp u q m e _ right).mp hy).1 h
  · intro h
    exact ⟨_,_,(sharp s r n d _ left).mpr ⟨by omega,by omega⟩,
      (sharp u q m e _ right).mpr ⟨le_rfl,hr⟩,h⟩

/-- A symmetric count error of k permits a smaller first count and a
larger second count, clipped at zero and the physical population.
The comparison has an exact linear form in k. -/
theorem error_budget (a b n m x y k : Nat) (h : x ≤ n) :
    Leads a b n m (x-k) (min m (y+k)) ↔
    b * (y*n) + a * (n*m) + k * (b*(n+m)) < b * (x*m) := by
  unfold Leads
  by_cases hk : k ≤ x
  · have eq : b * (x*m) = b * ((x-k)*m) + b*(k*m) := by
      rw [← Nat.mul_add, ← Nat.add_mul, Nat.sub_add_cancel hk]
    have mul : b*(y*n)+k*(b*(n+m)) = b*((y+k)*n)+b*(k*m) := by ring
    by_cases hy : y+k ≤ m
    · rw [min_eq_right hy]
      omega
    · rw [min_eq_left (by omega : m ≤ y+k)]
      have cap : b * ((x-k)*m) ≤ b*(m*n) := by
        rw [Nat.mul_comm m n]
        exact Nat.mul_le_mul_left _ (Nat.mul_le_mul_right _ (by omega))
      have cap' := Nat.mul_le_mul_left b (Nat.mul_le_mul_right n (show m ≤ y+k by omega))
      omega
  · have cap : b*(x*m) ≤ k*(b*(n+m)) := by
      have v := Nat.mul_le_mul_left b (Nat.mul_le_mul (show x ≤ k by omega) (show m ≤ n+m by omega))
      exact v.trans_eq (by ring)
    rw [Nat.sub_eq_zero_of_le (by omega : x ≤ k), Nat.zero_mul, Nat.mul_zero]
    omega

/-- Post-baseline completions. The count on day zero is unobserved.
All observations refer to strictly later days. -/
def Growth (n d k : Nat) : Prop :=
  ∃ f : Nat → Nat, Monotone f ∧ (∀ t, f t ≤ n) ∧ f d = f 0 + k ∧
    ∀ i ∈ s, ∃ t, (r i).first ≤ t ∧ t ≤ (r i).last ∧ f t = (r i).count

/-- If a permissible count x can be reached, one may begin with any count
up to x and no higher than any observation, then lift the trajectory. -/
theorem growth_iff (n d k : Nat) (hd : 0 < d)
    (start : ∀ i ∈ s, 0 < (r i).first) :
    Growth s r n d k ↔
      ∃ x, Fits s r n d x ∧ k ≤ x ∧ ∀ i ∈ s, x ≤ (r i).count + k := by
  constructor
  · rintro ⟨f,inc,cap,atD,obs⟩
    refine ⟨f d,⟨f,inc,cap,rfl,obs⟩,by omega,fun i hi => ?_⟩
    obtain ⟨t,_,_,ht⟩ := obs i hi
    have h := inc (Nat.zero_le t)
    omega
  · rintro ⟨x,⟨f,inc,cap,atD,obs⟩,hk,h⟩
    let g := fun t : Nat => if t = 0 then x-k else max (x-k) (f t)
    have bound := cap d
    refine ⟨g,?_,?_,?_,fun i hi => ?_⟩
    · intro t u le
      have ord := inc le
      unfold g
      split_ifs <;> omega
    · intro t
      have ht := cap t
      unfold g
      split <;> omega
    · simp [g,hd.ne',atD]
      omega
    · obtain ⟨t,l,u,eq⟩ := obs i hi
      have pos := (start i hi).trans_le l
      have le := h i hi
      exact ⟨t,l,u,by simp [g,pos.ne',eq,show x-k ≤ (r i).count by omega]⟩

/-- For a nonempty feasible interval, subtract the smallest report from
the lower bound (floor at zero). The upper bound is unchanged. -/
theorem growth_sharp (n d k : Nat) (hd : 0 < d)
    (start : ∀ i ∈ s, 0 < (r i).first)
    (rows : Ordered s r n) (ok : already s r d + pending s r n d ≤ n) :
    Growth s r n d k ↔
      k + pending s r n d ≤ n ∧ ∀ i ∈ s, already s r d ≤ (r i).count + k := by
  rw [growth_iff s r n d k hd start]
  constructor
  · rintro ⟨x,h,hk,le⟩
    obtain ⟨lo,hi⟩ := (sharp s r n d x rows).mp h
    exact ⟨by omega,fun i hi => lo.trans (le i hi)⟩
  · rintro ⟨hi,le⟩
    refine ⟨max k (already s r d), (sharp s r n d _ rows).mpr ⟨by omega,by omega⟩,
      by omega,fun i hi => ?_⟩
    have h := le i hi
    omega

/-- An observed lower bound on completions at receipt can rule out a
lead on new completions, even with no information on the comparator. -/
theorem prior_limit (a b n m prior k y : Nat)
    (space : prior + k ≤ n) (limit : b * (n-prior) ≤ a * n) :
    ¬ Leads a b n m k y := by
  have small : k ≤ n-prior := by omega
  have le := Nat.mul_le_mul_right m ((Nat.mul_le_mul_left b small).trans limit)
  rw [Nat.mul_assoc,Nat.mul_assoc] at le
  unfold Leads
  omega

/-- Certify any deadline in a window at once. A lower bound from
the start and an upper bound from the end suffice on two monotone paths.
Neither the gap nor the outcome of the pointwise test need be monotone. -/
theorem during (a b n m l r x y : Nat) (f g : Nat → Nat) (inc : Monotone f) (up : Monotone g)
    (lo : x ≤ f l) (hi : g r ≤ y) (gap : Leads a b n m x y) :
    ∀ d, l ≤ d → d ≤ r → Leads a b n m (f d) (g d) := by
  intro d left right
  exact easier _ _ _ _ _ _ _ _ (lo.trans (inc left)) ((up right).trans hi) gap

/-- A favorable corner that misses the hurdle rules out every deadline
in that window, even if the two series advance on different days. -/
theorem nowhere (a b n m l r x y : Nat) (f g : Nat → Nat) (inc : Monotone f) (up : Monotone g)
    (hi : f r ≤ x) (lo : y ≤ g l) (gap : ¬ Leads a b n m x y) :
    ∀ d, l ≤ d → d ≤ r → ¬ Leads a b n m (f d) (g d) := by
  intro d left right wins
  exact gap (easier _ _ _ _ _ _ _ _ ((inc right).trans hi) (lo.trans (up left)) wins)

end ResearchLab.Completion
