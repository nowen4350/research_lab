import Std.Tactic

/-! Sparse inequalities over whole units. A solver supplies a plan and a
subset of rows. Neither search procedure enters the proof. -/
namespace ResearchLab.LinearCertificate

/-- need + sum(spend) ≤ base + rate * k + sum(receive).
A variable index can repeat to represent an integer coefficient. -/
structure Row where
  spend : List Nat
  receive : List Nat
  need : Nat := 0
  base : Nat := 0
  rate : Nat := 0

def value (x : Nat → Nat) (indices : List Nat) := (indices.map x).sum

def holds (x : Nat → Nat) (k : Nat) (r : Row) : Prop :=
  r.need + value x r.spend ≤ r.base + r.rate * k + value x r.receive

def feasible (rows : List Row) (k : Nat) (x : Nat → Nat) : Prop :=
  ∀ r ∈ rows, holds x k r

def plan (xs : List Nat) (i : Nat) := xs[i]?.getD 0

def accepts (rows : List Row) (k : Nat) (xs : List Nat) : Bool :=
  rows.all fun r => decide (r.need + value (plan xs) r.spend ≤
    r.base + r.rate * k + value (plan xs) r.receive)

theorem primal {rows k xs} (h : accepts rows k xs = true) : feasible rows k (plan xs) := by
  simpa [accepts, List.all_eq_true, feasible, holds] using h

def select (rows : List Row) (mask : List Bool) : List Row :=
  ((rows.zip mask).filter (·.2)).map Prod.fst

theorem add_rows {k x} (rows : List Row) (ok : feasible rows k x) :
    (rows.map Row.need).sum + value x (rows.flatMap Row.spend) ≤
    (rows.map Row.base).sum + (rows.map Row.rate).sum * k + value x (rows.flatMap Row.receive) := by
  induction rows with
  | nil => simp [value]
  | cons r rs ih =>
    have hr := ok r (by simp)
    have hs := ih (fun a ha => ok a (by simp [ha]))
    simp only [holds, value, List.map_cons, List.sum_cons, List.flatMap_cons, List.map_append,
      List.sum_append, Nat.add_mul] at hr hs ⊢
    omega

theorem same_value (x : Nat → Nat) {a b : List Nat} (perm : a.Perm b) :
    value x a = value x b := by
  induction perm with
  | nil => rfl
  | cons _ _ ih => simp only [value, List.map_cons, List.sum_cons] at ih ⊢; omega
  | swap => simp only [value, List.map_cons, List.sum_cons]; omega
  | trans _ _ h h' => exact h.trans h'

/-- Surplus variables on the left can be dropped because they are nonnegative.
Check variable multiplicity, not just set membership. -/
def balanced (rs : List Row) (cost surplus : List Nat) : Bool :=
  (rs.flatMap Row.receive ++ surplus).isPerm (rs.flatMap Row.spend ++ cost)

theorem dual {rows : List Row} {mask : List Bool} {cost surplus : List Nat}
    (balance : balanced (select rows mask) cost surplus = true)
    {k x} (ok : feasible rows k x) :
    let rs := select rows mask
    (rs.map Row.need).sum ≤ (rs.map Row.base).sum + (rs.map Row.rate).sum * k + value x cost := by
  let rs := select rows mask
  have sub : feasible rs k x := by
    intro r hr
    obtain ⟨⟨a,b⟩,hab,rfl⟩ := List.mem_map.mp hr
    exact ok a (List.of_mem_zip (List.mem_filter.mp hab).1).1
  have h := add_rows rs sub
  have perm : (rs.flatMap Row.receive ++ surplus).Perm (rs.flatMap Row.spend ++ cost) :=
    List.isPerm_iff.mp balance
  have cancel := same_value x perm
  simp only [value, List.map_append, List.sum_append] at h cancel
  change (rs.map Row.need).sum ≤ (rs.map Row.base).sum + (rs.map Row.rate).sum * k + value x cost
  unfold value
  omega


structure Cut where
  mask : List Bool
  surplus : List Nat

/-- A row selection certifying a lower bound at one allowance. -/
def proves (rows : List Row) (cost : List Nat) (c : Cut) (k b : Nat) : Bool :=
  let rs := select rows c.mask
  balanced rs cost c.surplus &&
    decide ((rs.map Row.base).sum + (rs.map Row.rate).sum * k + b ≤ (rs.map Row.need).sum)

theorem lower {rows cost c k b} (cert : proves rows cost c k b = true)
    {x} (ok : feasible rows k x) : b ≤ value x cost := by
  simp only [proves, Bool.and_eq_true, decide_eq_true_eq] at cert
  have h := dual cert.1 ok
  dsimp only at h
  omega

theorem relax {rows k k' x} (h : feasible rows k x) (more : k ≤ k') : feasible rows k' x := by
  intro r hr
  have hr' := h r hr
  have le := Nat.mul_le_mul_left r.rate more
  unfold holds at *
  omega

def within (rows : List Row) (cost : List Nat) (k b : Nat) : Prop :=
  ∃ x, feasible rows k x ∧ value x cost ≤ b

/-- A primal at the bend, one flat lower bound and a stricter bound just
before the bend. No property of the optimizer is required. -/
def check (rows : List Row) (cost : List Nat) (pace stock : Nat)
    (xs : List Nat) (flat strict : Cut) : Bool :=
  accepts rows pace xs && decide (value (plan xs) cost = stock) &&
  proves rows cost flat 0 stock && decide (((select rows flat.mask).map Row.rate).sum = 0) &&
  proves rows cost strict (pace-1) (stock+1)

theorem threshold {rows cost pace stock xs flat strict}
    (h : check rows cost pace stock xs flat strict = true) :
    (∀ k b, within rows cost k b → stock ≤ b) ∧
    (∀ k, within rows cost k stock ↔ pace ≤ k) := by
  simp only [check, Bool.and_eq_true, decide_eq_true_eq] at h
  obtain ⟨⟨⟨⟨planOk, total⟩, lo⟩, zero⟩, before⟩ := h
  constructor
  · rintro k b ⟨x,hx,hb⟩
    have cert : proves rows cost flat k stock = true := by
      simpa [proves,zero] using lo
    exact Nat.le_trans (lower cert hx) hb
  · intro k
    constructor
    · rintro ⟨x,hx,hb⟩
      by_cases enough : pace ≤ k
      · exact enough
      have := lower before (relax hx (by omega : k ≤ pace-1))
      omega
    · intro enough
      exact ⟨plan xs, relax (primal planOk) enough, Nat.le_of_eq total⟩

end ResearchLab.LinearCertificate
