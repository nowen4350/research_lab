import ResearchLab.Economics.CheapTalk

/-! What does a costly public signal add to a speech? A sender chooses
whether to show a qualifying record. The receiver wants to approve exactly
in the high state. All quantities are illustrative, in integer units. -/

namespace ResearchLab.VerifiedSignal

open CheapTalk

/-- An exact interval of feasible new units. Requires a partition, stable
units, and a valid upper bound on old units still counted at measurement. -/
theorem interval (total oldLimit fresh : Nat) :
    (∃ old ≤ oldLimit, old + fresh = total) ↔
      total - oldLimit ≤ fresh ∧ fresh ≤ total := by
  constructor
  · rintro ⟨_, _, _⟩
    omega
  · rintro ⟨_, _⟩
    exact ⟨total - fresh, by omega, by omega⟩

/-- With effort cost per new unit, the least attainable cost is paid when
the largest allowed stock of old units can actually be counted. -/
theorem minimum_cost (total oldLimit unit budget : Nat) :
    (∃ old ≤ oldLimit, ∃ fresh, old + fresh = total ∧ unit * fresh ≤ budget) ↔
      unit * (total - oldLimit) ≤ budget := by
  constructor
  · rintro ⟨old, lim, fresh, eq, afford⟩
    exact Nat.le_trans (Nat.mul_le_mul_left unit (by omega : total - oldLimit ≤ fresh)) afford
  · intro afford
    obtain ⟨old,h,e⟩ := (interval total oldLimit (total-oldLimit)).mpr ⟨Nat.le_refl _, by omega⟩
    exact ⟨old,h,_,e,afford⟩

/-- A signal incurs a cost even when the receiver ignores it. -/
def utility (gain cost : Bool → Int) (s m act : Bool) : Int :=
  pay gain s act - if m then cost s else 0

def Stable (gain cost : Bool → Int) (w : Bool → Nat)
    (send act : Bool → Bool) : Prop :=
  (∀ s m, utility gain cost s m (act m) ≤ utility gain cost s (send s) (act (send s))) ∧
  (∀ m a, score w send m a ≤ score w send m (act m))

theorem free (gain : Bool → Int) (w : Bool → Nat) (send act : Bool → Bool) :
    Stable gain (fun _ => 0) w send act ↔ Equilibrium gain w send act := by
  simp [Stable, Equilibrium, utility]

theorem literal (gain cost : Bool → Int) (w : Bool → Nat) :
    Stable gain cost w id id ↔ gain false ≤ cost false ∧ cost true ≤ gain true := by
  constructor
  · intro h
    have l := h.1 false true
    have r := h.1 true false
    simp [utility, pay] at l r
    omega
  · rintro ⟨lo,hi⟩
    constructor
    · intro s m
      cases s <;> cases m <;> simp [utility, pay] <;> omega
    · intro m a
      cases m <;> cases a <;> simp [score]

/-- Both types can also stay silent. The receiver ignores an off-path signal. -/
theorem silent (gain cost : Bool → Int) (w : Bool → Nat)
    (nn : ∀ s, 0 ≤ cost s) (best : Bool) (major : ∀ s, w s ≤ w best) :
    Stable gain cost w (fun _ => false) (fun _ => best) := by
  constructor
  · intro s m
    have := nn s
    cases m <;> simp [utility] <;> omega
  · exact (pooling gain w false best major).2

/-- If low types want approval and costs are nonnegative, silence cannot
identify only the high type. A separate decision requires literal reports. -/
theorem unique_informative {gain cost : Bool → Int} {w : Bool → Nat}
    (positive : ∀ s, 0 < w s) (wants : 0 < gain false) (nn : 0 ≤ cost false)
    {send act : Bool → Bool} (eq : Stable gain cost w send act)
    (diff : act (send false) ≠ act (send true)) :
    send = id ∧ act = id := by
  have sep : send false ≠ send true := fun e => diff (congrArg act e)
  have correct (s : Bool) : act (send s) = s := by
    have recvr := eq.2 (send s) s
    have pos := positive s
    cases hs : act (send s) <;> cases s <;> simp_all [score, Ne.symm sep]
  have l := eq.1 false (send true)
  rw [correct true, correct false] at l
  have low : send false = false := by
    cases a : send false <;> cases b : send true <;>
      simp [utility, pay, a, b] at sep l ⊢ <;> omega
  have high : send true = true := by cases b : send true <;> simp_all
  have same : send = id := by funext s; cases s <;> assumption
  rw [same] at correct
  exact ⟨same, funext correct⟩

/-- Existence, without assuming selection of the informative equilibrium. -/
theorem possible (gain cost : Bool → Int) (w : Bool → Nat)
    (positive : ∀ s, 0 < w s) (wants : 0 < gain false) (nn : 0 ≤ cost false) :
    (∃ send act, Stable gain cost w send act ∧ act (send false) ≠ act (send true)) ↔
    gain false ≤ cost false ∧ cost true ≤ gain true := by
  constructor
  · rintro ⟨send,act,h,diff⟩
    obtain ⟨a,b⟩ := unique_informative positive wants nn h diff
    rw [a,b] at h
    exact (literal _ _ _).mp h
  · intro h
    exact ⟨id,id,(literal _ _ _).mpr h, by decide⟩

end ResearchLab.VerifiedSignal
