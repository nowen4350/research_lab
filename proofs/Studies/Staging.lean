import ResearchLab.Economics.StagedCapital
import Mathlib.Tactic.NormNum

namespace Studies.Staging
open ResearchLab.StagedCapital

def comparison : List (String × List Nat) := [
    ("scenario", [30, 160, 100, 1, 10, 19, 20, 70, 60, 20]),
    ("states", [82, 1, 57, 1, 30381, 200, 76, 1]),
    ("switch", [2400, 15181, 5000, 18981, 13, 19, 61943, 999]),
    ("capital", [1205413, 1287010, 751349, 637105, 38200461, 32647, 4296704, 751349, 3388361, 637105])]

/-- At a probability q the fast part costs 0.1 instead of 100.
The slow part costs 70 today, or 60 with 20 lost value later. -/
noncomputable def law (q : ℝ) : List (ℝ × ℝ × ℝ) :=
  [(1-q,19/20*(160-100),19/20*(60+20)),
   (q,19/20*(160-1/10),19/20*(60+20))]

noncomputable def ready (q : ℝ) := prepared (law q)
noncomputable def wait (q : ℝ) := ev delay (law q)
noncomputable def today : ℝ := 30 - 100 + 19/20 * 160

theorem amounts (q : ℝ) :
    today = 82 ∧ ready q = 57 + 18981/200*q ∧ wait q = 15181/200*q := by
  unfold today ready wait prepared law
  simp only [ev,run,delay]
  norm_num [max_def]
  constructor <;> ring

/-- The strict advantage of complete construction, deferral and
building only the slow part, including every interior probability. -/
theorem policies (q : ℝ) :
    (max (ready q-70) (wait q) < today-70 ↔ q < 2400/15181) ∧
    (max (today-70) (ready q-70) < wait q ↔ 2400/15181 < q ∧ q < 13/19) ∧
    (max (today-70) (wait q) < ready q-70 ↔ 13/19 < q) := by
  obtain ⟨t,r,w⟩ := amounts q
  rw [max_lt_iff, max_lt_iff, max_lt_iff]
  refine ⟨?_,?_,?_⟩
  · constructor
    · rintro ⟨_,_⟩; linarith
    · intro; constructor <;> linarith
  · constructor <;> rintro ⟨_,_⟩ <;> constructor <;> linarith
  · constructor
    · rintro ⟨_,_⟩; linarith
    · intro; constructor <;> linarith

/-- Minimum willingness to pay for early capacity, allowing a seller
to change its price with the belief but before learning the state. -/
theorem minimum (q : ℝ) :
    61943/999 ≤ ceiling today (ready q) (wait q) ∧
    (ceiling today (ready q) (wait q) = 61943/999 ↔ q = 5000/18981) := by
  obtain ⟨t,r,w⟩ := amounts q
  unfold ceiling
  rcases le_total today (ready q) with h|h
  · rw [max_eq_right h]
    constructor
    · linarith
    · constructor <;> intro <;> linarith
  · rw [max_eq_left h]
    constructor
    · linarith
    · constructor <;> intro <;> linarith

theorem seller (q : ℝ) :
    (∃ a : ℝ, 70 < a ∧ wait q < max (today-a) (ready q-a)) ↔
    q < 2400/15181 ∨ 13/19 < q := by
  rw [bargain, ← early, lt_max_iff]
  obtain ⟨t,r,w⟩ := amounts q
  constructor <;> rintro (h|h)
  · left; linarith
  · right; linarith
  · left; linarith
  · right; linarith

theorem midpoint :
    wait (1/2) - delay (ready (1/2)) 76 = 19/2 ∧
    ready (1/2)-70 < wait (1/2) ∧
    delay (ready (1/2)) 76 < ready (1/2)-70 := by
  obtain ⟨_,r,w⟩ := amounts (1/2)
  rw [r,w]
  norm_num [delay,max_def]

end Studies.Staging
