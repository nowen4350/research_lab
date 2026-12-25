import Std.Tactic

/-! One dated supply can meet demand either one or two periods later.
A cap is applied to each supply separately, rounding down. -/

namespace ResearchLab.TwoDates

structure Period where
  demand : Nat
  incoming : Nat

def quota (k amount : Nat) := amount * k / 1000

theorem monotone_quota {k l : Nat} (le : k ≤ l) (amount : Nat) :
    quota k amount ≤ quota l amount :=
  Nat.div_le_div_right (Nat.mul_le_mul_left _ le)

/-- An assignment can choose how much of the older lot to use. -/
def Possible (k old : Nat) : List Period → Prop
  | [] => True
  | p :: rest => ∃ a, a ≤ old ∧ a ≤ p.demand ∧ p.demand-a ≤ quota k p.incoming ∧
      Possible k (quota k p.incoming - (p.demand-a)) rest

def works (k old : Nat) : List Period → Bool
  | [] => true
  | p :: rest => decide (p.demand-old ≤ quota k p.incoming) &&
      works k (quota k p.incoming - (p.demand-old)) rest

theorem relax {k l : Nat} (le : k ≤ l) (ms : List Period)
    {old new : Nat} (more : old ≤ new) (ok : Possible k old ms) :
    Possible l new ms := by
  induction ms generalizing old new with
  | nil => trivial
  | cons p ms ih =>
    obtain ⟨a,ha,hd,hn,h⟩ := ok
    have raised := monotone_quota le p.incoming
    exact ⟨a,by omega,hd,by omega,ih (by omega) h⟩

theorem oldest_first (ms : List Period) (k old : Nat) :
    works k old ms = true ↔ Possible k old ms := by
  induction ms generalizing old with
  | nil => simp [works,Possible]
  | cons p ms ih =>
    simp only [works,Bool.and_eq_true,decide_eq_true_eq,ih,Possible]
    constructor
    · rintro ⟨hd,h⟩
      refine ⟨min old p.demand,by omega,by omega,by omega,?_⟩
      exact relax (Nat.le_refl k) _ (by omega) h
    · rintro ⟨a,ha,hd,hn,h⟩
      exact ⟨by omega, relax (Nat.le_refl k) _ (by omega) h⟩

/-- Sharp feasibility threshold given adjacent successful and failed trials. -/
theorem boundary (ms : List Period) (first k : Nat)
    (lower : works k (quota k first) ms = false)
    (upper : works (k+1) (quota (k+1) first) ms = true) (m : Nat) :
    Possible m (quota m first) ms ↔ k < m := by
  constructor
  · intro h
    by_cases q : m ≤ k
    · have impossible := (oldest_first ms k _).mpr (relax q ms (monotone_quota q first) h)
      simp [lower] at impossible
    · omega
  · intro q
    exact relax q ms (monotone_quota q first) ((oldest_first _ _ _).mp upper)

end ResearchLab.TwoDates
