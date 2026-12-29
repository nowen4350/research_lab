import ResearchLab.Information.JointMove
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Tactic.Ring

/-!
A persistent state from any finite set. Each action pays a state-dependent
amount and returns one bit. Only that bit is observed. Waiting has zero
relative payoff and the same report distribution in every state.
-/
namespace ResearchLab.Experiment

open JointMove

inductive Move where
  | wait | test | other

/-- Payoffs are relative to waiting. Probabilities and payoffs repeat
conditional on the fixed state, independently of previous signals. -/
structure Environment (S : Type) where
  waiting : Chance
  signal : S → Chance
  rival : S → Chance
  gain : S → ℚ
  alternative : S → ℚ

/-- A plan can remember the entire history. Its two children need not agree
even when the report has no information about the state. -/
inductive Plan : ℕ → Type where
  | done : Plan 0
  | act {n} (a : Move) (yes no : Plan n) : Plan (n+1)

variable {S : Type} (e : Environment S)

def payoff : {n : ℕ} → Plan n → S → ℚ
  | _, .done, _ => 0
  | _, .act a y z, s =>
    let yes := payoff y s
    let no := payoff z s
    match a with
    | .wait => mix e.waiting yes no
    | .test => e.gain s + mix (e.signal s) yes no
    | .other => e.alternative s + mix (e.rival s) yes no

/-- With probability a, test and reverse its bit. Otherwise wait and
generate a fresh bit with probability k. This reproduces the rival report
with at least its immediate payoff in each state. -/
structure Simulation (a k : Chance) : Prop where
  law : ∀ s, (e.rival s).p = a.p * (1 - (e.signal s).p) + (1 - a.p) * k.p
  reward : ∀ s, e.alternative s ≤ a.p * e.gain s

abbrev Score (S : Type) := (S → ℚ) → ℚ

def yesMass (w : S → ℚ) (s : S) := w s * (e.signal s).p

def noMass (w : S → ℚ) (s : S) := w s * (1 - (e.signal s).p)

variable [Fintype S]

/-- Unnormalised weights also cover branches of probability zero. -/
def value {n} (p : Plan n) (w : S → ℚ) : ℚ := ∑ s, w s * payoff e p s

def reward (w : S → ℚ) : ℚ := ∑ s, w s * e.gain s

def testValue (v : Score S) (w : S → ℚ) : ℚ :=
  reward e w + v (yesMass e w) + v (noMass e w)

/-- Only two candidates remain. Stop forever or test now. -/
def solve : ℕ → Score S
  | 0 => fun _ => 0
  | n+1 => fun w => max 0 (testValue e (solve n) w)

theorem longer (n : ℕ) (w : S → ℚ) : solve e n w ≤ solve e (n+1) w := by
  induction n generalizing w with
  | zero => exact le_max_left _ _
  | succ n ih =>
    simp only [solve]
    apply max_le_max (le_refl _)
    unfold testValue
    exact add_le_add (add_le_add (le_refl _) (ih _)) (ih _)

theorem test_split {n} (y z : Plan n) (w : S → ℚ) :
    value e (.act .test y z) w =
    reward e w + value e y (yesMass e w) + value e z (noMass e w) := by
  simp only [value, payoff, mix, reward, yesMass, noMass, ← Finset.sum_add_distrib]
  apply Finset.sum_congr rfl
  intro s _
  ring

theorem wait_split {n} (y z : Plan n) (w : S → ℚ) :
    value e (.act .wait y z) w = mix e.waiting (value e y w) (value e z w) := by
  simp only [value, payoff, mix, Finset.mul_sum, ← Finset.sum_add_distrib]
  apply Finset.sum_congr rfl
  intro s _
  ring

omit [Fintype S] in
theorem shadow {a k} (h : Simulation e a k) {n} (y z : Plan n) (s : S) :
    payoff e (.act .other y z) s ≤
    mix a (payoff e (.act .test z y) s) (mix k (payoff e y s) (payoff e z s)) := by
  simp only [payoff, mix, h.law s]
  apply (add_le_add_left (h.reward s) _).trans
  exact le_of_eq (by ring)

/-- Simulate the alternative even when the two successor plans differ. -/
theorem simulation_bound {a k} (h : Simulation e a k) {n} (y z : Plan n)
    {w : S → ℚ} {u : ℚ} (hw : ∀ s, 0 ≤ w s)
    (ht : value e (.act .test z y) w ≤ u)
    (hy : value e y w ≤ u) (hz : value e z w ≤ u) :
    value e (.act .other y z) w ≤ u := by
  apply le_trans _ (mix_bound a ht (mix_bound k hy hz))
  simp only [value, mix, Finset.mul_sum, ← Finset.sum_add_distrib]
  apply Finset.sum_le_sum
  intro s _
  apply (mul_le_mul_of_nonneg_left (shadow e h y z s) (hw s)).trans
  exact le_of_eq (by unfold mix; ring)

/-- The bound allows plans that wait, change their minds, or try the
alternative at any history. -/
theorem upper {a k} (h : Simulation e a k) {n} (p : Plan n)
    {w : S → ℚ} (hw : ∀ s, 0 ≤ w s) : value e p w ≤ solve e n w := by
  induction n generalizing w with
  | zero => cases p; simp [value, payoff, solve]
  | succ n ih =>
    have step (y z : Plan n) : value e (.act .test y z) w ≤ solve e (n+1) w := by
      rw [test_split]
      apply le_trans _ (le_max_right _ _)
      exact add_le_add (add_le_add (le_refl _)
        (ih y (w := yesMass e w) fun s => mul_nonneg (hw s) (e.signal s).lo))
        (ih z (w := noMass e w) fun s => mul_nonneg (hw s) (sub_nonneg.mpr (e.signal s).hi))
    have later (x : Plan n) := (ih x hw).trans (longer e n w)
    cases p with
    | act a y z =>
      cases a with
      | test => exact step y z
      | wait => rw [wait_split]; exact mix_bound e.waiting (later y) (later z)
      | other => exact simulation_bound e h y z hw (step z y) (later y) (later z)

def stop : (n : ℕ) → Plan n
  | 0 => .done
  | n+1 => .act .wait (stop n) (stop n)

omit [Fintype S] in
theorem stopped (n : ℕ) (s : S) : payoff e (stop n) s = 0 := by
  induction n with
  | zero => rfl
  | succ n ih => simp [stop, payoff, mix, ih]

/-- The builder knows the weights, never the realized state. -/
theorem attain (n : ℕ) (w : S → ℚ) : ∃ p : Plan n, value e p w = solve e n w := by
  induction n generalizing w with
  | zero => exact ⟨.done, by simp [value, payoff, solve]⟩
  | succ n ih =>
    simp only [solve]
    by_cases h : testValue e (solve e n) w ≤ 0
    · exact ⟨stop (n+1), by simp [value, stopped, max_eq_left h]⟩
    · obtain ⟨y, hy⟩ := ih (yesMass e w)
      obtain ⟨z, hz⟩ := ih (noMass e w)
      exact ⟨.act .test y z, by rw [max_eq_right (le_of_not_ge h), test_split, hy, hz]; rfl⟩

/-- With uninformative reports a costly test cannot pay at any horizon. -/
theorem silent (q : Chance) (same : ∀ s, (e.signal s).p = q.p)
    (n : ℕ) (w : S → ℚ) (cost : reward e w ≤ 0) : solve e n w = 0 := by
  induction n generalizing w with
  | zero => rfl
  | succ n ih =>
    have yes : reward e (yesMass e w) ≤ 0 := by
      apply le_trans _ (mul_nonpos_of_nonpos_of_nonneg cost q.lo)
      simp only [reward, yesMass, same, Finset.sum_mul]
      exact le_of_eq (Finset.sum_congr rfl fun _ _ => by ring)
    have no : reward e (noMass e w) ≤ 0 := by
      apply le_trans _ (mul_nonpos_of_nonpos_of_nonneg cost (sub_nonneg.mpr q.hi))
      simp only [reward, noMass, same, Finset.sum_mul]
      exact le_of_eq (Finset.sum_congr rfl fun _ _ => by ring)
    simp only [solve, testValue, ih _ yes, ih _ no, add_zero, max_eq_left cost]

end ResearchLab.Experiment
