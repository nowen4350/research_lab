import Mathlib.Data.Int.Basic

/-! A finite policy game with perfect information. Payoffs are comparable
    only within a player. A pressure-only settlement and a resort to force
    are alternative endpoints in this one round. -/

namespace ResearchLab.Crisis

/-- Waiting is worth zero. A costly escalation loses all ties.
    A negotiated demand is made only when strictly better than waiting. -/
def choose (deal force : ℤ) : ℕ :=
  if max 0 deal < force then 2 else if 0 < deal then 1 else 0

def utility (deal force : ℤ) (a : ℕ) : ℤ :=
  if a = 2 then force else if a = 1 then deal else 0

variable (d f : ℤ)

theorem value : utility d f (choose d f) = max (max 0 d) f := by
  unfold choose
  split
  · simp [utility]; omega
  · split <;> simp [utility] <;> omega

theorem rational (a : ℕ) : utility d f a ≤ utility d f (choose d f) := by
  rw [value]
  unfold utility
  split_ifs <;> simp_all <;> omega

theorem force_iff : choose d f = 2 ↔ max 0 d < f := by
  unfold choose
  split_ifs <;> simp_all

theorem waiting_iff : choose d f = 0 ↔ d ≤ 0 ∧ f ≤ 0 := by
  unfold choose
  split_ifs <;> simp_all <;> omega

theorem deal_iff : choose d f = 1 ↔ 0 < d ∧ f ≤ d := by
  unfold choose
  split_ifs <;> simp_all <;> omega

/-- More value from the peaceful option alone cannot turn force on. -/
theorem substitute (e : ℤ) (h : d ≤ e) (off : choose d f ≠ 2) :
    choose e f ≠ 2 := by
  simp only [ne_eq,force_iff] at off ⊢
  omega

/-- Compare both changes, accounting for the option to wait. -/
theorem switch (e g : ℤ) :
    choose e g = 2 ↔ max 0 d - f + (max 0 e - max 0 d) < g - f := by
  rw [force_iff]
  omega

/-- A response worth net surplus s relative to abstaining. -/
def respond (s : ℤ) : Bool := decide (0 ≤ s)

def received (s : ℤ) (act : Bool) : ℤ := if act then s else 0

theorem response_best (s : ℤ) (act : Bool) :
    received s act ≤ received s (respond s) := by
  cases act <;> by_cases h : 0 ≤ s <;> simp [received,respond,h]
  omega

/-- The outside government can bear costs up to its surplus.
    The local actor values autonomy at localValue and receives a support
    increment if backed. A claim yields benefit gain only if accepted.
    Force has its own continuation value net of costs. -/
structure Game where
  resolve : ℤ
  localValue : ℤ
  support : ℤ
  demandGain : ℤ
  demandCost : ℤ
  solo : ℤ
  penalty : ℤ

variable (w : Game) (e p : ℤ)

def backs : Bool := respond (w.resolve-e)

def holds : Bool :=
  respond (w.localValue + (if backs w e then w.support else 0) - p)

def claim : ℤ := (if holds w e p then 0 else w.demandGain) - w.demandCost

def conflict : ℤ := w.solo - (if backs w e then w.penalty else 0)

def outcome : ℕ := choose (claim w e p) (conflict w e)

theorem policy : backs w e = true ↔ e ≤ w.resolve := by
  simp only [backs,respond,decide_eq_true_eq]
  omega

theorem local_choice : holds w e p = true ↔
    p ≤ w.localValue + (if backs w e then w.support else 0) := by
  simp only [holds,respond,decide_eq_true_eq]
  omega

/-- The two best responses are prescribed even on paths not taken.
    The first mover cannot improve on its chosen terminal payoff. -/
theorem equilibrium (us localAct : Bool) (a : ℕ) :
    received (w.resolve-e) us ≤ received (w.resolve-e) (backs w e) ∧
    received (w.localValue+(if backs w e then w.support else 0)-p) localAct ≤
      received (w.localValue+(if backs w e then w.support else 0)-p) (holds w e p) ∧
    utility (claim w e p) (conflict w e) a ≤
      utility (claim w e p) (conflict w e) (outcome w e p) :=
  ⟨response_best .., response_best .., rational ..⟩

/-- Keep outside response fixed and vary only the inducement.
    A greater chance of obtaining an agreement can remove the
    incentive to use force, even if its payoff stays positive. -/
theorem local_channel (p' : ℤ) (gain : 0 ≤ w.demandGain) (cost : p ≤ p')
    (no : outcome w e p ≠ 2) : outcome w e p' ≠ 2 := by
  apply substitute (claim w e p) (conflict w e) _ _ no
  unfold claim
  simp only [local_choice]
  split_ifs <;> simp_all <;> omega

/-- A change in economic exposure large enough to switch outside support.
    Compare against *both* alternatives after support is lost. -/
theorem support_loss (e' : ℤ) (before : e ≤ w.resolve) (after : w.resolve < e') :
    (outcome w e p ≠ 2 ∧ outcome w e' p = 2) ↔
      w.solo - w.penalty ≤ max 0 (claim w e p) ∧
        max 0 (claim w e' p) < w.solo := by
  have old := (policy w e).mpr before
  have new : backs w e' = false := Bool.eq_false_iff.mpr (by rw [ne_eq,policy]; omega)
  simp [outcome, force_iff, conflict, old, new]

/-- Varying only the outside cost within a response region has no effect. -/
theorem plateau (e' : ℤ) (h : (e ≤ w.resolve) ↔ (e' ≤ w.resolve)) :
    outcome w e p = outcome w e' p := by
  have same : backs w e = backs w e' := by
    rw [Bool.eq_iff_iff,policy,policy,h]
  unfold outcome claim holds conflict
  rw [same]

end ResearchLab.Crisis
