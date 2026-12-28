import Mathlib.Data.Rat.Defs
import Mathlib.Tactic.Linarith

/-! Compose finite decision trees without remembering irrelevant history.
The two coordinates are the buyer's and seller's additive payoffs. In a
choice the named player sees the node and chooses the first arm on a tie.
Callers put hidden draws below the choices that cannot observe them. -/
namespace ResearchLab.Rollout

abbrev Pay := ℚ × ℚ

inductive Player where
  | buyer
  | seller

def score : Player → Pay → ℚ
  | .buyer, x => x.1
  | .seller, x => x.2

inductive Stage (S : Type) where
  | next (reward : Pay) (state : S)
  | lottery (p : ℚ) (a b : Stage S)
  | choice (who : Player) (a b : Stage S)

variable {S T : Type}

def choose (who : Player) (a b : Pay) : Pay :=
  if score who b ≤ score who a then a else b

def mix (p : ℚ) (a b : Pay) : Pay :=
  (p*a.1 + (1-p)*b.1, p*a.2 + (1-p)*b.2)

def solve (v : S → Pay) : Stage S → Pay
  | .next r s => (r.1 + (v s).1, r.2 + (v s).2)
  | .lottery p a b => mix p (solve v a) (solve v b)
  | .choice who a b => choose who (solve v a) (solve v b)

def relabel (key : S → T) : Stage S → Stage T
  | .next r s => .next r (key s)
  | .lottery p a b => .lottery p (relabel key a) (relabel key b)
  | .choice who a b => .choice who (relabel key a) (relabel key b)

def value (step : S → Stage S) (finish : S → Pay) : ℕ → S → Pay
  | 0 => finish
  | n+1 => fun s => solve (value step finish n) (step s)

/-- Every node in a stage has the same value under either representation. -/
theorem solve_relabel (key : S → T) (v : T → Pay) (a : Stage S) :
    solve (v ∘ key) a = solve v (relabel key a) := by
  induction a with
  | next => rfl
  | lottery _ _ _ h k => simp only [relabel, solve, h, k]
  | choice _ _ _ h k => simp only [relabel, solve, h, k]

/-- Stage trees agree as ordered, labelled trees, including the player
who acts, information revealed by the node, rewards, and chance weights.
For a probabilistic reading every lottery weight must be in [0,1]. -/
theorem compress (key : S → T) (full : S → Stage S) (small : T → Stage T)
    (endS : S → Pay) (endT : T → Pay)
    (closed : ∀ s, relabel key (full s) = small (key s))
    (terminal : ∀ s, endS s = endT (key s)) (n : ℕ) :
    value full endS n = value small endT n ∘ key := by
  induction n with
  | zero => exact funext terminal
  | succ _ ih =>
    funext s
    simp only [value, ih, solve_relabel, closed, Function.comp_apply]

/-- One paid service or a free trial. The trial wins half the time and
teaches the buyer the next setting with certainty. Both follow-up values
are measured from the buyer's viewpoint before any independent reset. -/
theorem fee_limit (fee known unknown : ℚ) :
    50 + known ≤ 100 - fee + unknown ↔ fee ≤ 50 - (known - unknown) := by
  constructor <;> intro h <;> linarith

end ResearchLab.Rollout
