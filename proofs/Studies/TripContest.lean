import ResearchLab.Economics.FloorMinimum

/-!
Transfer to yukicoder No.3397. Only the signs and the endpoint change.
The returned index witnesses the maximum even when several indices tie.
-/
namespace Studies.TripContest

open ResearchLab.FloorMinimum

def score (m : Nat) (a b : Int) (c d i : Nat) : Int :=
  a * i + b * ((c*i + d) / m : Nat)

def maximize (n m : Nat) (a b : Int) (c d : Nat) (hn : 0 < n) (hm : 0 < m) :
    {i : Nat // i < n ∧ ∀ t, t < n → score m a b c d t ≤ score m a b c d i} := by
  let f : Rule := ⟨c,m,d,-a,-b,hm⟩
  let z := minimize f (n-1)
  refine ⟨z.val, by have := z.property.1; omega, ?_⟩
  intro t ht
  have h := z.property.2 t (by omega)
  simp only [cost, level, f, Int.neg_mul, score] at h ⊢
  omega

end Studies.TripContest
