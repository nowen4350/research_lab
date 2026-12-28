import ResearchLab.Information.Rollout

/-! Two hidden center shifts, a single setting and a service contract. -/
namespace Studies.Overnight
open ResearchLab.Rollout

def fits (x shift tol : ℚ) : Prop :=
  -tol ≤ x + shift ∧ x + shift ≤ tol

/-- The whole set of possible center shifts fits exactly up to the tolerance. -/
theorem robust_iff (gap tol : ℚ) (h : 0 ≤ gap) :
    (∃ x, fits x gap tol ∧ fits x (-gap) tol) ↔ gap ≤ tol := by
  constructor
  · rintro ⟨x, ⟨_, a⟩, ⟨b, _⟩⟩
    linarith
  · intro six
    exact ⟨0, by unfold fits; constructor <;> linarith, by unfold fits; constructor <;> linarith⟩

/-- A direct experiment can remove an unknown shift if it persists. -/
theorem after_reading (s tol : ℚ) (h : 0 ≤ tol) : fits (-s) s tol := by
  unfold fits
  constructor <;> linarith

/-- Histories that differ only in an audit counter can be merged. -/
def counted {S : Type} (stage : S → Stage S) (x : S × ℕ) : Stage (S × ℕ) :=
  relabel (fun s => (s, x.2+1)) (stage x.1)

theorem count_irrelevant {S : Type} (stage : S → Stage S) (n : ℕ) :
    value (counted stage) (fun _ => (0,0)) n =
    value stage (fun _ => (0,0)) n ∘ Prod.fst := by
  apply compress
  · intro x
    unfold counted
    induction stage x.1 with
    | next => rfl
    | lottery _ _ _ h k => simp only [relabel, h, k]
    | choice _ _ _ h k => simp only [relabel, h, k]
  · intro
    rfl

/-- If the diagnostic result is reusable with probability 4/5, and
next period knowing it is worth 50, the nondisclosing service can ask 10. -/
theorem renewal (fee : ℚ) : 50 + (4/5)*50 ≤ 100 - fee + 0 ↔ fee ≤ 10 := by
  rw [fee_limit]
  constructor <;> intro h <;> linarith

end Studies.Overnight
