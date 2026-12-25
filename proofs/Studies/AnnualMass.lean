import ResearchLab.Economics.Claimants

/-! 2025 installed capacity versus an annual output target, in kg.
    These are conditional quantities. They contain no ownership,
    qualification or bill of materials inference. -/

namespace Studies.AnnualMass

open ResearchLab.Claimants

structure Totals where
  name : String
  production : ℕ
  installed : ℕ
  leading : ℕ
  later : ℕ
  deriving Repr, DecidableEq

def materials : List Totals := [
  ⟨"Antimony", 110000000, 191540000, 60000000, 203925000⟩,
  ⟨"Copper", 23000000000, 29774900000, 6653000000, 32603100000⟩,
  ⟨"Graphite (natural)", 1800000000, 4028620000, 2820000000, 4855620000⟩,
  ⟨"Niobium", 112000000, 125760500, 115500000, 136065500⟩,
  ⟨"Potash", 49000000000, 67335700000, 20496000000, 79138300000⟩,
  ⟨"Silicon", 4700000000, 10044000000, 8700000000, 10569000000⟩,
  ⟨"Silver", 26000000, 29027000, 6000000, 30084000⟩,
  ⟨"Tungsten", 85000000, 120336000, 83900000, 131836000⟩]

def exposed (t : Totals) : ℕ := t.production - (t.installed-t.leading)

def favorable (t : Totals) : ℕ := t.production - 11*(t.later-t.leading)/10

theorem counts :
    materials.length = 8 ∧
    (materials.filter (fun t => exposed t > 0)).length = 6 ∧
    (materials.filter (fun t => favorable t > 0)).map Totals.name =
      ["Niobium","Silicon","Tungsten"] := by
  decide +kernel

def leading : ℕ := 115500000
def outside : ℕ := 10260500
def apparent : ℕ := 9900000
def remainder : ℕ := 112000000 - apparent

/-- The global balance can require this pool even while an individual
    buyer has a feasible assignment at each end of its range. -/
theorem both :
    0 < 112000000 - outside ∧
      Market leading outside apparent remainder 0 0 ∧
      Market leading outside apparent remainder 0 apparent := by
  rw [reduce,reduce,ResearchLab.Exposure.interval,ResearchLab.Exposure.interval]
  decide +kernel

theorem threshold (r : ℕ)
    (h : ∃ q, Market leading outside apparent remainder r q) :
    (∀ q, Market leading outside apparent remainder r q → 0 < q) ↔ 360500 < r := by
  rw [forced _ _ _ _ _ h]
  unfold outside apparent
  omega

theorem accepted (q : ℕ) :
    Market leading (95*outside/100) apparent remainder 0 q ↔
      152525 ≤ q ∧ q ≤ 9900000 := by
  rw [sharp _ _ _ _ _ _ (by decide) (by decide) (by decide)]
  rfl

/-- Lower matched Canadian shipment weight and the chapter's material
    conversion. The content estimate is an assumption, not an assay. -/
def gross : ℕ := 5570680
def nonUS : ℕ := gross*65/100
def narrow : ℕ := 6700000

theorem repeated :
    nonUS = 3620942 ∧ 360500*10 < nonUS ∧
      apparent + nonUS - outside = 3260442 ∧
      narrow + nonUS - outside = 60442 := by
  decide +kernel

/-- Preserving a tenth of this illustrative demand already changes
    feasibility for the broad measure. It does not for the narrower one. -/
theorem distinction :
    ¬ Market leading outside apparent remainder (nonUS/10) 0 ∧
      Market leading outside narrow (112000000-narrow) (nonUS/10) 0 := by
  rw [reduce,reduce,ResearchLab.Exposure.interval,ResearchLab.Exposure.interval]
  decide +kernel

end Studies.AnnualMass
