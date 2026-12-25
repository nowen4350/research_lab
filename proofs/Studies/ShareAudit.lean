import ResearchLab.Economics.ReportedShares

/-! DLA annual examples. Assume exact reported kg and an absolute error in
    percentage points. All magnitudes are for the published quantities.
    Calendar years and fiscal years may have different denominators. -/

namespace Studies.ShareAudit

open ResearchLab.ReportedShares

def kg (k : Bool) : ℚ := if k then 1436 else 2960

def pct (k : Bool) : ℚ := if k then 8 else 10

def both : Finset Bool := {false, true}

theorem tolerance (e : ℚ) (h : 0 ≤ e) :
    Common both kg pct e ↔ 2330/1099 ≤ e := by
  rw [threshold both kg pct ⟨false,by decide⟩ (by intro i _; cases i <;> decide)
    (by intro i _; cases i <;> decide) e h]
  constructor
  · intro ok
    exact (show (2330:ℚ)/1099 = contrast kg pct true false by decide +kernel) ▸
      ok true (by decide) false (by decide)
  · intro hp i _ j _
    refine le_trans ?_ hp
    cases i <;> cases j <;> decide +kernel

theorem rounding : ¬ Common both kg pct (1/2) := by
  rw [tolerance _ (by norm_num)]
  decide +kernel

theorem attainable : Fits both kg pct (2330/1099) (100 / (439600/18)) := by
  intro i _
  cases i <;> decide +kernel

theorem moving (old recent : ℚ) (ho : 0 < old) (hn : 0 < recent)
    (earlier : pct false - 1/2 ≤ (100/old)*kg false ∧ (100/old)*kg false ≤ pct false + 1/2)
    (later : pct true - 1/2 ≤ (100/recent)*kg true ∧ (100/recent)*kg true ≤ pct true + 1/2) :
    100 * recent < 68 * old := by
  have lo := ((interval _ _ _ _ ho (by norm_num) (by decide +kernel)).mp earlier).1
  have hi := ((interval _ _ _ _ hn (by norm_num) (by decide +kernel)).mp later).2
  norm_num [kg,pct] at lo hi
  linarith

/-- Different scenarios match the same cumulative receipts. An unknown
    undelivered balance can mask any later nonnegative production. -/
theorem balance (extra : ℚ) (hx : 0 ≤ extra) :
    ∃ ending : ℚ, 0 ≤ ending ∧ kg false + kg true + extra = 4396 + ending := by
  exact ⟨extra,hx,by norm_num [kg]⟩

end Studies.ShareAudit
