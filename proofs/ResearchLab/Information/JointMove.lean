import Mathlib.Data.Rat.Defs
import Mathlib.Tactic.Linarith

/-!
A finite simultaneous game, viewed from one player's side against a fixed
opponent. Both see a public state. The opponent's draw is independent of
the player's current randomization. The deviation may remember every past
action and signal, even when several histories share one public state.
-/
namespace ResearchLab.JointMove

structure Chance where
  p : ℚ
  lo : 0 ≤ p
  hi : p ≤ 1

def mix (p : Chance) (a b : ℚ) : ℚ := p.p * a + (1 - p.p) * b

theorem mix_mono (p : Chance) {a b c d : ℚ} (h : a ≤ c) (k : b ≤ d) :
    mix p a b ≤ mix p c d := by
  exact add_le_add (mul_le_mul_of_nonneg_left h p.lo)
    (mul_le_mul_of_nonneg_left k (sub_nonneg.mpr p.hi))

theorem mix_bound (p : Chance) {a b c : ℚ} (h : a ≤ c) (k : b ≤ c) :
    mix p a b ≤ c := by
  apply (mix_mono p h k).trans
  unfold mix
  linarith

structure Branch (S : Type) where
  reward : ℚ
  discount : ℚ
  positive : 0 ≤ discount
  news : Chance
  next : Bool → S

structure Game (S : Type) where
  live : ℕ → S → Prop
  opponent : ℕ → S → Chance
  branch : ℕ → S → Bool → Bool → Branch S
  closed : ∀ n s, live (n+1) s → ∀ i j b, live n ((branch n s i j).next b)

variable {S : Type} (g : Game S)

/-- Index n means n additional rounds after the current one. -/
def arm (n : ℕ) (s : S) (w : Bool → Bool → Bool → ℚ) (i : Bool) : ℚ :=
  let payoff := fun j =>
    let e := g.branch n s i j
    e.reward + e.discount * mix e.news (w i j true) (w i j false)
  mix (g.opponent n s) (payoff true) (payoff false)

def child (n : ℕ) (s : S) (f : S → ℚ) (i j b : Bool) : ℚ :=
  f ((g.branch n s i j).next b)

theorem arm_mono (n : ℕ) (s : S) (i : Bool) {v w : Bool → Bool → Bool → ℚ}
    (h : ∀ i j b, v i j b ≤ w i j b) : arm g n s v i ≤ arm g n s w i := by
  unfold arm
  apply mix_mono <;> apply add_le_add (le_refl _) <;>
    apply mul_le_mul_of_nonneg_left _ (Branch.positive _) <;>
    apply mix_mono <;> apply h

/-- A single mixture is chosen BEFORE the other player's action j.
Afterwards, even identical successors can use distinct continuation plans. -/
def attainable : ℕ → S → ℚ → Prop
  | 0, _, x => x = 0
  | n+1, s, x => ∃ (p : Chance) (w : Bool → Bool → Bool → ℚ),
      (∀ i j b, attainable n ((g.branch n s i j).next b) (w i j b)) ∧
      x = mix p (arm g n s w true) (arm g n s w false)

def value (policy : ℕ → S → Chance) : ℕ → S → ℚ
  | 0, _ => 0
  | n+1, s =>
    let w := child g n s (value policy n)
    mix (policy n s) (arm g n s w true) (arm g n s w false)

variable (policy : ℕ → S → Chance) (low high : ℕ → S → ℚ)

/-- The tables need only enclose two pure moves above and the proposed
mixture below at each live node. Their entries may have been rounded out. -/
structure Certificate : Prop where
  base : ∀ s, g.live 0 s → low 0 s ≤ 0 ∧ 0 ≤ high 0 s
  floor : ∀ n s, g.live (n+1) s →
    low (n+1) s ≤ mix (policy n s)
      (arm g n s (child g n s (low n)) true) (arm g n s (child g n s (low n)) false)
  ceiling : ∀ n s, g.live (n+1) s → ∀ i,
    arm g n s (child g n s (high n)) i ≤ high (n+1) s

theorem follow (cert : Certificate g policy low high) (n : ℕ) (s : S) (live : g.live n s) :
    low n s ≤ value g policy n s := by
  induction n generalizing s with
  | zero => exact (cert.base s live).1
  | succ n ih =>
    rw [value]
    apply (cert.floor n s live).trans
    apply mix_mono <;> apply arm_mono <;> intro i j b <;>
      exact ih _ (g.closed n s live i j b)

theorem deviate (cert : Certificate g policy low high) (n : ℕ) (s : S) (live : g.live n s)
    (x : ℚ) (plan : attainable g n s x) : x ≤ high n s := by
  induction n generalizing s x with
  | zero =>
    rw [attainable] at plan
    rw [plan]
    exact (cert.base s live).2
  | succ n ih =>
    rw [attainable] at plan
    obtain ⟨p, w, sub, rfl⟩ := plan
    have cont : ∀ i j b, w i j b ≤ child g n s (high n) i j b :=
      fun i j b => ih _ (g.closed n s live i j b) _ (sub i j b)
    exact mix_bound p ((arm_mono g n s true cont).trans (cert.ceiling n s live true))
      ((arm_mono g n s false cont).trans (cert.ceiling n s live false))

theorem gain (cert : Certificate g policy low high) (n : ℕ) (s : S) (live : g.live n s)
    (x : ℚ) (plan : attainable g n s x) :
    x - value g policy n s ≤ high n s - low n s :=
  sub_le_sub (deviate g policy low high cert n s live x plan)
    (follow g policy low high cert n s live)

end ResearchLab.JointMove
