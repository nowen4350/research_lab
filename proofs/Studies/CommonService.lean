import ResearchLab.Economics.Participation

/-! A hypothetical continuity accord. Required consent and two possible
    providers are roles, never assertions about an actual actor's motives.
    Mixed strategies, enforcement and the choice among equilibria are open. -/

namespace Studies.CommonService

open ResearchLab.Participation

inductive Role where
  | consent
  | agency
  | cooperative
  deriving DecidableEq

open Role

def roster : Finset Role := {consent,agency,cooperative}

def localRule : Rule Role where
  good s := consent ∈ s ∧ (agency ∈ s ∨ cooperative ∈ s)
  larger h a := ⟨h a.1,a.2.imp (fun h₁ => h h₁) (fun h₂ => h h₂)⟩

theorem agreement (v c : Role → ℝ) (positive : ∀ i, 0 < c i) :
    Possible localRule v c roster ↔
      c consent ≤ v consent ∧ (c agency ≤ v agency ∨ c cooperative ≤ v cooperative) := by
  rw [existence _ _ _ _ positive]
  simp [localRule,willing,roster]

theorem coordination (v c : Role → ℝ) (positive : ∀ i, 0 < c i)
    (everyone : ∀ i, c i ≤ v i) :
    Possible localRule v c roster ∧ Stable localRule v c ∅ ∧
    ¬ Stable localRule v c roster := by
  refine ⟨(agreement _ _ positive).mpr ⟨everyone _,Or.inl (everyone _)⟩,
    idle _ _ _ (fun i => (positive i).le) ?_,?_⟩
  · intro i
    cases i <;> simp [localRule]
  · intro stable
    have ok : localRule.good roster := by simp [localRule,roster]
    have essential := ((characterize _ _ _ _ positive ok).mp stable).1
    exact essential agency (by simp [roster]) (by simp [localRule,roster])

/-- A schematic threshold for making a costly recovery program worthwhile.
    u and d are days without normal service, k is usable buffer days.
    There is no price attached to the tools used to cause an outage. -/
def restored (u d k : ℕ) := (u-k) - (d-k)

theorem days (u d k : ℕ) (h : d ≤ u) :
    restored u d k = min (u-d) (u-k) := by
  unfold restored
  omega

theorem overlap (u d k extra : ℕ) :
    restored u d (k+extra) ≤ restored u d k := by
  unfold restored
  omega

/-- Require a strict surplus for all probabilities inside the interval.
    Cost here is the net program cost, excluding benefits already counted
    by the daily social value. -/
theorem robust_investment (l r margin fee : ℝ) (n : ℕ)
    (lo : l ≤ r) (hm : 0 ≤ margin) :
    (∀ p, l ≤ p → p ≤ r → fee < p * margin * n) ↔ fee < l * margin * n := by
  constructor
  · exact fun h => h l le_rfl lo
  · intro h p hl _
    exact h.trans_le (mul_le_mul_of_nonneg_right (mul_le_mul_of_nonneg_right hl hm)
      (Nat.cast_nonneg n))

end Studies.CommonService
