import ResearchLab.Economics.TripRange

/-!
Order encoding of the delivery budget question in clauses of at most two
literals. The reverse proof accepts arbitrary Boolean assignments. It does
not assume that the assignment already comes from a plan.
-/
namespace ResearchLab.Trips.SAT

/-- true selects an X threshold, false selects Y. -/
structure Lit where
  axis : Bool
  index : Nat
  sign : Bool
  deriving DecidableEq

abbrev Clause := Lit × Lit
abbrev Formula := List Clause
abbrev Assignment := Bool → Nat → Bool

def holds (s : Assignment) (l : Lit) := s l.axis l.index = l.sign
def valid (f : Formula) (s : Assignment) :=
  ∀ p ∈ f, holds s p.1 ∨ holds s p.2

def code (z : Plan) : Assignment := fun a i => decide (i ≤ if a then z.1 else z.2)

/-- Threshold 0 true, sentinel false, and higher thresholds imply lower ones. -/
def chain (a : Bool) (n : Nat) : Formula :=
  (⟨a,0,true⟩,⟨a,0,true⟩) :: (⟨a,n+1,false⟩,⟨a,n+1,false⟩) ::
  (List.range (n+1)).map fun i => (⟨a,i+1,false⟩,⟨a,i,true⟩)

def cut (s : Assignment) (a : Bool) (n x : Nat) :=
  x ≤ n ∧ ∀ i, i ≤ n+1 → (s a i = true ↔ i ≤ x)

theorem chain_ok (s : Assignment) (a : Bool) (n : Nat) :
    valid (chain a n) s ↔ s a 0 = true ∧ s a (n+1) = false ∧
      ∀ i, i ≤ n → (s a (i+1) = false ∨ s a i = true) := by
  simp [chain, valid, holds, Nat.lt_succ_iff]

theorem encode_chain {s : Assignment} {a : Bool} {n x : Nat} (h : cut s a n x) :
    valid (chain a n) s := by
  rw [chain_ok]
  have get := h.2
  have cap := h.1
  refine ⟨(get 0 (by omega)).2 (by omega), ?_, ?_⟩
  · have e := get (n+1) (by omega)
    cases k : s a (n+1) <;> simp [k] at * <;> omega
  · intro i hi
    cases eq : s a (i+1)
    · exact Or.inl rfl
    · have := (get (i+1) (by omega)).mp eq
      exact Or.inr ((get i (by omega)).mpr (by omega))

theorem decode_chain {s : Assignment} {a : Bool} {n : Nat} (h : valid (chain a n) s) :
    ∃ x, cut s a n x := by
  obtain ⟨first,last,step⟩ := (chain_ok s a n).mp h
  have aux (k : Nat) (hk : k ≤ n+1) :
      ∃ x, x ≤ k ∧ ∀ i, i ≤ k → (s a i = true ↔ i ≤ x) := by
    induction k with
    | zero =>
      exact ⟨0,Nat.le_refl _,by intro i hi; simp [show i=0 by omega, first]⟩
    | succ k ih =>
      obtain ⟨x,lim,get⟩ := ih (by omega)
      cases eq : s a (k+1) with
      | false =>
        refine ⟨x,by omega,?_⟩
        intro i hi
        by_cases le : i ≤ k
        · exact get i le
        · rw [show i = k+1 by omega,eq]
          simp; omega
      | true =>
        have head := (step k (by omega)).resolve_left (by simp [eq])
        have := (get k (by omega)).mp head
        refine ⟨k+1,by omega,?_⟩
        intro i hi
        by_cases le : i ≤ k
        · rw [get i le]; omega
        · simp [show i = k+1 by omega,eq]
  obtain ⟨x,lim,get⟩ := aux (n+1) (by omega)
  have endper := get (n+1) (by omega)
  rw [last] at endper
  exact ⟨x,by simp at endper; omega,get⟩

variable (m : Menu) (o : Order) (cash : Nat)

/-- Forbid any Y count at or above this threshold if X reaches i. -/
def stop (i : Nat) :=
  if i ≤ o.trips ∧ m.u*i ≤ cash then
    1 + min o.yCap (min (o.trips-i) ((cash-m.u*i)/m.v))
  else 0

theorem stop_bound (i : Nat) : stop m o cash i ≤ o.yCap+1 := by
  unfold stop
  split <;> omega

theorem below {i j : Nat} (cap : j ≤ o.yCap) :
    j < stop m o cash i ↔ i+j ≤ o.trips ∧ m.u*i + m.v*j ≤ cash := by
  unfold stop
  split
  · have h := Nat.le_div_iff_mul_le m.v_pos (x := j) (y := cash-m.u*i)
    rw [Nat.mul_comm j] at h
    omega
  · omega

def formula : Formula :=
  chain true o.xCap ++ chain false o.yCap ++
    (List.range (o.xCap+1)).map (fun i =>
      (⟨true,i+1,true⟩, ⟨false,min (o.yCap+1) (fill m o i),true⟩)) ++
    (List.range (o.xCap+1)).map (fun i =>
      (⟨true,i,false⟩, ⟨false,stop m o cash i,false⟩))

theorem clauses (s : Assignment) : valid (formula m o cash) s ↔
    (valid (chain true o.xCap) s ∧ valid (chain false o.yCap) s) ∧
    (∀ i, i ≤ o.xCap → s true (i+1) = true ∨ s false (min (o.yCap+1) (fill m o i)) = true) ∧
    (∀ i, i ≤ o.xCap → s true i = false ∨ s false (stop m o cash i) = false) := by
  have combine (l r : Formula) : valid (l++r) s ↔ valid l s ∧ valid r s := by
    constructor
    · exact fun h => ⟨fun p hp => h p (List.mem_append_left _ hp),
        fun p hp => h p (List.mem_append_right _ hp)⟩
    · rintro ⟨lft,rgt⟩ p hp
      exact (List.mem_append.mp hp).elim (lft p) (rgt p)
  rw [formula, combine, combine, combine, and_assoc]
  simp [valid, holds, Nat.lt_succ_iff, and_assoc]

theorem encode {z : Plan} (h : Range.allowed m o cash z) : valid (formula m o cash) (code z) := by
  have xc := h.1.1
  have yc := h.1.2.1
  have cap := h.1.2.2.1
  have size := h.1.2.2.2
  have price := h.2
  unfold bill at price
  rw [clauses]
  refine ⟨⟨encode_chain (x := z.1) ⟨xc, fun i _ => by simp [code]⟩,
    encode_chain (x := z.2) ⟨yc, fun i _ => by simp [code]⟩⟩, ?_, ?_⟩
  · intro i hi
    simp only [code, if_true, Bool.false_eq_true, if_false, decide_eq_true_eq]
    by_cases le : z.1 ≤ i
    · have load := Nat.mul_le_mul_left m.a le
      have enough := (fill_le m o i z.2).mpr (by omega)
      right; omega
    · left; omega
  · intro i hi
    by_cases le : i ≤ z.1
    · have cheaper := Nat.mul_le_mul_left m.u le
      have bound := (below m o cash (i := i) yc).mpr ⟨by omega, by omega⟩
      right
      simp [code,Nat.not_le_of_lt bound]
    · left; simp [code,le]

theorem decode {s : Assignment} (h : valid (formula m o cash) s) :
    ∃ z, Range.allowed m o cash z := by
  obtain ⟨⟨cx,cy⟩,load,cost⟩ := (clauses m o cash s).mp h
  obtain ⟨x,xcap,getX⟩ := decode_chain cx
  obtain ⟨y,ycap,getY⟩ := decode_chain cy
  have minload := load x xcap
  rw [getX (x+1) (by omega), getY _ (Nat.min_le_left _ _)] at minload
  have yes := (getX x (by omega)).mpr (Nat.le_refl _)
  have low := (cost x xcap).resolve_left (by simp [yes])
  have enough : y < stop m o cash x := by
    have e := getY _ (stop_bound m o cash x)
    rw [low] at e
    simp at e
    exact e
  have pay := (below m o cash ycap).mp enough
  exact ⟨(x,y), ⟨xcap, ycap, pay.1, (fill_le m o x y).mp (by omega)⟩, pay.2⟩

theorem equivalent :
    (∃ s, valid (formula m o cash) s) ↔ ∃ z, Range.allowed m o cash z :=
  ⟨fun ⟨_,h⟩ => decode m o cash h, fun ⟨z,h⟩ => ⟨code z, encode m o cash h⟩⟩

/-- Given the numbers, either produce a plan encoding a satisfying assignment
or prove no assignment at all can satisfy the formula. -/
def answer (f : Formula) : Option Plan → Prop
  | none => ¬ ∃ s, valid f s
  | some z => Range.allowed m o cash z ∧ valid f (code z)

def solve : {z : Option Plan // answer m o cash (formula m o cash) z} := by
  let best := Blocks.solve m o
  have h := best.property
  cases e : best.val with
  | none =>
    rw [e] at h
    refine ⟨none, ?_⟩
    intro yes
    obtain ⟨z,ok,_⟩ := (equivalent m o cash).mp yes
    exact h z ok
  | some z =>
    rw [e] at h
    if price : bill m z ≤ cash then
      exact ⟨some z, ⟨h.1,price⟩, encode m o cash ⟨h.1,price⟩⟩
    else
      refine ⟨none, ?_⟩
      intro yes
      obtain ⟨w,ok,le⟩ := (equivalent m o cash).mp yes
      exact price (Nat.le_trans (h.2 w ok) le)

/-- A supplied formula outside this family or order receives no answer.
This version pays for verifying the complete encoding. -/
def inspect (f : Formula) : Option {z : Option Plan // answer m o cash f z} :=
  if h : f = formula m o cash then some ⟨(solve m o cash).val,h.symm ▸ (solve m o cash).property⟩
  else none

end ResearchLab.Trips.SAT
