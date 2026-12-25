import ResearchLab.Economics.Workstream
import ResearchLab.Economics.Standby
import Mathlib.Tactic.NormNum

/-! Qualified alternative service is counted once. The same two sellers
    can give common or independent coverage. All small numbers here are
    synthetic service units. -/

namespace Studies.Backups

open ResearchLab.Workstream ResearchLab.Standby

/-- A maximum-marginal rule over two slots achieves at least three
    quarters of the best coverage. The proof applies to every feasible
    comparator, so finding its optimizer is unnecessary. -/
theorem two_slots {ι α : Type*} [DecidableEq ι] (b : Book ι α) (s t : Finset ι)
    (size : t.card ≤ 2) (path : Run b t ∅ 2 s) :
    3 * service b t ≤ 4 * service b s := by
  have h := geometric b s t ∅ 2 2 size path
  norm_num [gap] at h
  omega

/-- Each alternative can meet one unit on the days it is available. -/
def days : Book Bool Bool where
  cases := {false,true}
  need _ := 1
  give day firm := if day = firm then 1 else 0

def shared : Book Bool Bool where
  cases := days.cases
  need := days.need
  give day _ := if day = true then 1 else 0

/-- Same two suppliers, same total volume per firm and different coverage
    solely because the available service periods overlap. -/
theorem timing :
    (∀ i : Bool, service days {i} = 1 ∧ service shared {i} = 1) ∧
    service days {false,true} = 2 ∧ service shared {false,true} = 1 := by
  constructor
  · intro i
    cases i <;> decide +kernel
  · decide +kernel

/-- A serial pair of complements invalidates diminishing returns.
    Do not transfer the greedy guarantee to this specification. -/
def kit : Plan Bool := .both (.unit false) (.unit true)

def kits (s : Finset Bool) : ℕ := volume (fun i => if i ∈ s then 1 else 0) kit

theorem complements :
    kits ∅ = 0 ∧ kits {false} = 0 ∧ kits {true} = 0 ∧ kits {false,true} = 1 := by
  decide +kernel

/-- Two nominal finishers with total capacity a+b use one common input
    with capacity u. Demand d is in complete units. -/
inductive Role where
  | left
  | right
  | common

def two : Plan Role := .both (.pool (.unit .left) (.unit .right)) (.unit .common)

def supplies (a b u : ℕ) : Role → ℕ
  | .left => a
  | .right => b
  | .common => u

theorem common (a b u d : ℕ) :
    deliver (supplies a b u) two d ↔ d ≤ a+b ∧ d ≤ u := by
  rw [feasible]
  exact Nat.le_min

theorem qualification (a b u d : ℕ) :
    (∀ added, ¬ deliver (supplies a (b+added) u) two d) ↔ u < d := by
  constructor
  · intro h
    have bad := h d
    rw [common] at bad
    omega
  · intro h added ok
    exact Nat.not_le.mpr h ((common ..).mp ok).2

/-- With inventory a and 3 inputs required per unit after a stage with
    fixed program ceiling u, solve for additional accepted inputs x. -/
theorem missing (a u d x : ℕ) :
    d ≤ output (.limit u (.recipe 2 (.plus a .here))) x ↔
      d ≤ u ∧ 3*d-a ≤ x := by
  rw [inverse]
  by_cases h : d ≤ u
  · simp [required,h,Nat.mul_comm]
  · simp [required,h]

/-- Three candidates, four unit needs. Selecting the diagonal first
    can be a tie for first place yet leave one case unserved. -/
inductive Candidate where
  | a
  | b
  | c
  deriving DecidableEq

open Candidate

def square : Book Candidate (Bool × Bool) where
  cases := {(false,false), (false,true), (true,false), (true,true)}
  need _ := 1
  give j i := match i with
    | a => if j.1 then 1 else 0
    | b => if j.1 then 0 else 1
    | c => if j.1 = j.2 then 1 else 0

theorem tight :
    (∀ i, service square {i} ≤ service square {c}) ∧
    (∀ i, service square (insert i {c}) ≤ service square {a,c}) ∧
    service square {a,c} = 3 ∧ service square {a,b} = 4 := by
  refine ⟨?_,?_,by decide +kernel,by decide +kernel⟩
  · intro i
    cases i <;> decide +kernel
  · intro i
    cases i <;> decide +kernel

/-- Qualified units in two periods. A and B are specialized, C
    contributes a single unit in both periods. -/
def peaks (n : ℕ) : Book Candidate Bool where
  cases := {false,true}
  need _ := n
  give j i := match i with
    | a => if j then n else 0
    | b => if j then 0 else n
    | c => 1

def assured (n : ℕ) (s : Finset Candidate) : ℕ :=
  min (covered (peaks n) s false) (covered (peaks n) s true)

/-- For arbitrarily large n, greedy for the worst period must start
    with C. No single addition to C brings that objective above one. -/
theorem worst (n : ℕ) (hn : 0 < n) :
    (∀ i : Candidate, i ≠ c → assured n {i} < assured n {c}) ∧
    (∀ i, assured n (insert i {c}) = 1) ∧ assured n {a,b} = n := by
  refine ⟨?_,?_,?_⟩
  · intro i h
    cases i <;> simp [assured,covered,peaks] at h ⊢ <;> omega
  · intro i
    cases i <;> simp [assured,covered,peaks] <;> omega
  · simp [assured,covered,peaks]

theorem arbitrarily_poor (factor : ℕ) :
    ∃ n, (∀ i : Candidate, i ≠ c → assured n {i} < assured n {c}) ∧
      ∀ i, factor * assured n (insert i {c}) < assured n {a,b} := by
  obtain ⟨h,keep,full⟩ := worst (factor+1) (Nat.succ_pos _)
  refine ⟨factor+1,h,?_⟩
  intro i
  rw [keep,full,mul_one]
  exact Nat.lt_succ_self _

/-- One slot, two windows. A serves more total demand, B alone
    maintains one unit of service in the second window. -/
def large (n : ℕ) : Book Bool Bool where
  cases := {false,true}
  need _ := n+2
  give j i := if i then (if j then 1 else n) else (if j then 0 else n+2)

theorem blind_spot (n : ℕ) :
    service (large n) {false} = n+2 ∧ service (large n) {true} = n+1 ∧
    covered (large n) {false} true = 0 ∧ covered (large n) {true} true = 1 ∧
    covered (large n) {true} false = n := by
  simp [service,covered,large]

end Studies.Backups
