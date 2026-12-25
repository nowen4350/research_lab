import Mathlib.Data.Int.Basic

/-! Three decisions with observable actions. A sender can pay to open a costly
    dispute. A receiver decides whether to maintain support. The sender can
    then end the dispute or prolong it. No commitment to relief is assumed.
    The two governments' units of utility may differ. -/

namespace ResearchLab.Relief

structure Game where
  resolve : ℤ
  sunk : ℤ
  avoidable : ℤ
  entry : ℤ
  backed : ℤ
  declined : ℤ
  keepBacked : ℤ
  keepDeclined : ℤ

variable (w : Game) (b : Bool)

/-- The sender's incremental return from continuing, given the receiver's
    choice. This can include costs, domestic benefits and reputation. -/
def advantage : ℤ := if b then w.keepBacked else w.keepDeclined

def keeps : Bool := decide (0 < advantage w b)

def sender (keep : Bool) : ℤ :=
  (if b then w.backed else w.declined) + (if keep then advantage w b else 0) - w.entry

theorem last_best (a : Bool) : sender w b a ≤ sender w b (keeps w b) := by
  cases a <;> simp only [sender,keeps,decide_eq_true_eq] <;> split_ifs <;> omega

/-- Common losses are borne either way once pressure has begun. -/
def receiver : ℤ :=
  (if b then w.resolve else 0) - w.sunk - (if keeps w b then w.avoidable else 0)

def supports : Bool := decide (receiver w false ≤ receiver w true)

theorem middle_best (a : Bool) : receiver w a ≤ receiver w (supports w) := by
  cases a <;> simp only [supports] <;>
    by_cases h : receiver w false ≤ receiver w true <;> simp [h]
  omega

/-- Benchmarked against no dispute, when nonnegative resolve gives support. -/
def offer : ℤ := sender w (supports w) (keeps w (supports w))

def starts : Bool := decide (w.backed < offer w)

def firstPayoff (a : Bool) : ℤ := if a then offer w else w.backed

theorem first_best (a : Bool) : firstPayoff w a ≤ firstPayoff w (starts w) := by
  cases a <;> simp only [firstPayoff,starts,decide_eq_true_eq] <;> split_ifs <;> omega

/-- A switch requires the additional loss to be avoidable if support
    is withheld and credible if support is maintained. Ties favor ending pressure and retaining support. -/
theorem response (hr : 0 ≤ w.resolve) (hl : 0 ≤ w.avoidable) :
    supports w = false ↔
      0 < w.keepBacked ∧ w.keepDeclined ≤ 0 ∧ w.resolve < w.avoidable := by
  simp only [supports,decide_eq_false_iff_not,receiver,keeps,advantage,
    decide_eq_true_eq, Bool.false_eq_true,↓reduceIte]
  split_ifs <;> omega

/-- If there is no entry, the receiver maintains its initial policy. -/
def finalSupport : Bool := if starts w then supports w else true

def changes : Prop := starts w = true ∧ supports w = false

theorem behavior : finalSupport w = false ↔ changes w := by
  unfold finalSupport changes
  split <;> simp_all

/-- The sender must also prefer the new continuation net of the entry cost. -/
theorem changes_iff (hr : 0 ≤ w.resolve) (hl : 0 ≤ w.avoidable) :
    changes w ↔ 0 < w.keepBacked ∧ w.keepDeclined ≤ 0 ∧
      w.resolve < w.avoidable ∧ w.entry < w.declined - w.backed := by
  by_cases h : supports w = false
  · obtain ⟨hb,hn,he⟩ := (response w hr hl).mp h
    simp [changes,starts,offer,h,sender,keeps,advantage,show ¬ (0 < w.keepDeclined) by omega,hb,hn,he]
    omega
  · have k := mt (response w hr hl).mpr h
    constructor
    · exact fun change => False.elim (h change.2)
    · exact fun g => False.elim (k ⟨g.1,g.2.1,g.2.2.1⟩)

/-- In a successful equilibrium the additional avoidable loss is never paid.
    An accounting loss can remain. -/
theorem realized (hr : 0 ≤ w.resolve) (hl : 0 ≤ w.avoidable) (h : changes w) :
    keeps w (supports w) = false ∧ receiver w (supports w) = -w.sunk := by
  have hn := ((changes_iff w hr hl).mp h).2.1
  simp [h.2,receiver,keeps,advantage,show ¬ (0 < w.keepDeclined) by omega]

/-- A common burden moves both payoffs by the same amount. -/
theorem sunk_irrelevant (x : ℤ) :
    supports { w with sunk := x } = supports w ∧
    starts { w with sunk := x } = starts w := by
  have hs : supports { w with sunk := x } = supports w := by
    rw [Bool.eq_iff_iff]
    simp only [supports,decide_eq_true_eq,receiver,keeps,advantage, Bool.false_eq_true,↓reduceIte]
    split_ifs <;> omega
  refine ⟨hs, ?_⟩
  unfold starts offer
  rw [hs]
  rfl

/-- Conditional on the receiver maintaining support, continuing benefits
    alone can justify entry. A visible dispute need not imply persuasion. -/
theorem no_change (h : supports w = true) :
    starts w = true ↔ w.entry < max 0 w.keepBacked := by
  simp only [starts,decide_eq_true_eq,offer,h,sender,keeps,advantage,↓reduceIte]
  split_ifs <;> omega

end ResearchLab.Relief
