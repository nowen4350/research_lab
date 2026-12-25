import ResearchLab.Economics.Reconciliation

/-! Net kg in the 2025 antimony oxide files. The allowance here is
    symmetric between reports, unlike the registered US-denominated test. -/

namespace Studies.MirrorMass

open ResearchLab.Reconciliation

def us : ℚ := 13643470
def exportBE : ℚ := 363986922 / 100
def comext : ℚ := 3762989
def inbound : ℚ := 456152954 / 100

theorem limits :
    ¬ compatible (5788/10000) exportBE us ∧
      compatible (5789/10000) exportBE us := by
  rw [possible exportBE us (5788/10000) (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel),
    possible exportBE us (5789/10000) (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)]
  decide +kernel

theorem all_three :
    ∃ q, 0 ≤ q ∧ agrees (5789/10000) exportBE q ∧
      agrees (5789/10000) comext q ∧ agrees (5789/10000) us q := by
  obtain ⟨q,h,left,right⟩ := limits.2
  exact ⟨q,h,left,intervening exportBE us comext q (5789/10000) (by decide +kernel) (by decide +kernel) (by decide +kernel)
    (by decide +kernel) left right,right⟩

theorem closed (actual other : ℚ) (h : 0 ≤ other)
    (cap : actual ≤ inbound) (enough : us * (3/4) ≤ actual + other) :
    567107296/100 ≤ other :=
  le_trans (by decide +kernel : (567107296:ℚ)/100 ≤ max 0 (us*(3/4) - inbound))
    (extra _ _ _ _ h cap enough)

theorem other_direction : exportBE * (3/4) < inbound := by decide +kernel

end Studies.MirrorMass
