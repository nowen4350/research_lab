import ResearchLab.Information
import Mathlib.Tactic.Linarith

/-! Information can be ignored. A paid observation must earn its fee against
both constant actions. We allow a single rule fixed before the rate is known. -/

namespace ResearchLab.Information

/-- Bound the gross loss of one feasible decision rule between a statewise
oracle and every allowed constant action. No signal accuracy is assumed. -/
theorem signal_bounds {State Signal Action : Type*}
    (states : Finset State) (weight : State → ℝ) (loss : State → Action → ℝ)
    (signal : State → Signal) (menu : Finset (Signal → Action)) (actions : Finset Action)
    (oracle : State → Action)
    (hw : ∀ s ∈ states, 0 ≤ weight s)
    (best : ∀ s ∈ states, ∀ a, loss s (oracle s) ≤ loss s a)
    (hne : actions.Nonempty) (ignore : ∀ a ∈ actions, (fun _ => a) ∈ menu) :
    ∃ rule ∈ menu, risk states weight loss oracle ≤ risk states weight loss (rule ∘ signal) ∧
      ∀ a ∈ actions, risk states weight loss (rule ∘ signal) ≤ risk states weight loss (fun _ => a) := by
  obtain ⟨rule, hr, beats⟩ := free_information states weight loss signal menu actions hne ignore
  exact ⟨rule, hr, oracle_bound states weight loss oracle _ hw (fun s hs => best s hs _), beats⟩

namespace Binary

/-- Gross expected saving on one signal branch. The conditional amounts
include the probability of this signal within each of the two states. -/
def branch (p win loss : ℝ) : ℝ := (1 - p) * win - p * loss

theorem decreasing {p q win loss : ℝ} (hw : 0 ≤ win) (hl : 0 ≤ loss) (h : p ≤ q) :
    branch q win loss ≤ branch p win loss := by
  unfold branch
  exact sub_le_sub (mul_le_mul_of_nonneg_right (sub_le_sub_left h 1) hw)
    (mul_le_mul_of_nonneg_right h hl)

/-- A rule chooses whether to switch from the baseline on each result.
The fee is paid once if the observation is purchased. -/
def earns (rule : Bool → Bool) (x y : ℝ) : ℝ :=
  (if rule true then x else 0) + (if rule false then y else 0)

def improves (rule : Bool → Bool) (x y fee : ℝ) : Prop :=
  fee < earns rule x y ∧ x + y + fee < earns rule x y

/-- A fixed rule beats both unobserved choices only by taking one branch.
The chosen branch and the avoided loss on the other must each cover the fee. -/
theorem improves_iff (rule : Bool → Bool) (x y fee : ℝ) (hc : 0 ≤ fee) :
    improves rule x y fee ↔
      (rule true = true ∧ rule false = false ∧ fee < x ∧ fee < -y) ∨
      (rule true = false ∧ rule false = true ∧ fee < y ∧ fee < -x) := by
  unfold improves earns
  cases h : rule true <;> cases k : rule false <;> simp <;> intro w
  · exact False.elim ((not_lt.mpr hc) w)
  · constructor <;> intro h' <;> linarith
  · constructor <;> intro h' <;> linarith
  · exact hc

/-- Neither the prior nor an optimal rule for a known prior need be estimated.
One decision rule must win for every rate in the nonempty interval. -/
theorem uniform_iff (lo hi a b c d fee : ℝ) (order : lo ≤ hi)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c) (hd : 0 ≤ d) (hf : 0 ≤ fee) :
    (∃ rule, ∀ p : ℝ, lo ≤ p → p ≤ hi →
      improves rule (branch p a b) (branch p c d) fee) ↔
    (fee < branch hi a b ∧ fee < -branch lo c d) ∨
    (fee < branch hi c d ∧ fee < -branch lo a b) := by
  constructor
  · rintro ⟨rule, works⟩
    have left := (improves_iff rule _ _ _ hf).mp (works lo le_rfl order)
    have right := (improves_iff rule _ _ _ hf).mp (works hi order le_rfl)
    rcases left with ⟨h, _, _, l⟩ | ⟨h, _, _, l⟩ <;>
      rcases right with ⟨k, _, r, _⟩ | ⟨k, _, r, _⟩
    · exact Or.inl ⟨r, l⟩
    · simp [h] at k
    · simp [h] at k
    · exact Or.inr ⟨r, l⟩
  · rintro (⟨x, y⟩ | ⟨x, y⟩)
    · refine ⟨id, fun p l r => (improves_iff id _ _ _ hf).mpr ?_⟩
      exact Or.inl ⟨rfl, rfl, x.trans_le (decreasing ha hb r),
        y.trans_le (neg_le_neg (decreasing hc hd l))⟩
    · refine ⟨Bool.not, fun p l r => (improves_iff Bool.not _ _ _ hf).mpr ?_⟩
      exact Or.inr ⟨rfl, rfl, x.trans_le (decreasing hc hd r),
        y.trans_le (neg_le_neg (decreasing ha hb l))⟩

end Binary
end ResearchLab.Information
