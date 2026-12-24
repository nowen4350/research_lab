import Std.Tactic

/-! Binary strategic communication. Only the sender observes the state.
The receiver gains one for matching it. A message has no direct payoff.
With positive state weights this is a pure Bayesian best response test.
An unused message gives zero receiver score for both actions. -/

namespace ResearchLab.CheapTalk

def pay (gain : Bool → Int) (state action : Bool) : Int :=
  if action then gain state else 0

/-- Unnormalized mass of correct choices after a given message. -/
def score (weight : Bool → Nat) (send : Bool → Bool) (msg action : Bool) : Nat :=
  if send action = msg then weight action else 0

def Equilibrium (gain : Bool → Int) (weight : Bool → Nat)
    (send act : Bool → Bool) : Prop :=
  (∀ s m, pay gain s (act m) ≤ pay gain s (act (send s))) ∧
  (∀ m a, score weight send m a ≤ score weight send m (act m))

/-- A literal report and literal response are stable exactly when the sender
weakly prefers a correct decision in both states. -/
theorem literal_iff (gain : Bool → Int) (weight : Bool → Nat) :
    Equilibrium gain weight id id ↔ gain false ≤ 0 ∧ 0 ≤ gain true := by
  constructor
  · intro h
    exact ⟨h.1 false true, h.1 true false⟩
  · rintro ⟨lo, hi⟩
    constructor
    · intro s m
      cases s <;> cases m <;> simp [pay, lo, hi]
    · intro m a
      cases m <;> cases a <;> simp [score]

/-- The receiver can always ignore a constant report and choose the more
likely state after either message. The sender cannot change that action. -/
theorem pooling (gain : Bool → Int) (weight : Bool → Nat) (msg best : Bool)
    (h : ∀ a, weight a ≤ weight best) :
    Equilibrium gain weight (fun _ => msg) (fun _ => best) := by
  constructor
  · exact fun _ _ => Int.le_refl _
  · intro m a
    by_cases same : msg = m <;> simp [score, same, h a]

/-- If the sender always wants approval, an approving message available to
one state is available to every state. The induced decision is constant. -/
theorem constant_action {gain : Bool → Int} {weight : Bool → Nat}
    {send act : Bool → Bool} (h : Equilibrium gain weight send act)
    (pref : ∀ s, 0 < gain s) : act (send false) = act (send true) := by
  have l := h.1 false (send true)
  have r := h.1 true (send false)
  have pl := pref false
  have pr := pref true
  cases hf : act (send false) <;> cases ht : act (send true) <;>
    simp [hf, ht, pay] at l r ⊢ <;> omega

/-- A different question from equilibrium. A binary message must convey
one binary instruction without error. A second fact may take either value
under either instruction. No variation in the message remains for that fact. -/
theorem exact_instruction (send : Bool → Bool → Bool) (act : Bool → Bool)
    (correct : ∀ order fact, act (send order fact) = order) (order : Bool) :
    send order false = send order true := by
  have a := correct order false
  have b := correct order true
  have c := correct (!order) false
  cases h₀ : send order false <;> cases h₁ : send order true <;>
    cases h₂ : send (!order) false <;> simp_all

end ResearchLab.CheapTalk
