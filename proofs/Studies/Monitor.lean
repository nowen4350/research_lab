import ResearchLab.Economics.DependencyPath

namespace Studies.Monitor

open ResearchLab DependencyPath

-- BEGIN monitor projection
def cellPath : List (String × String) := [
  ("VN:monitor", "VN:display_module"),
  ("VN:display_module", "CN:open_cell")]
def gain : ℕ := 6986901
def minimumGrams : ℕ := 500
def driverUnits : ℕ := 148584884
def driverKg : ℕ := 95919925
def plainUnits : ℕ := 23488526
def plainKg : ℕ := 562786
-- END monitor projection

/-- Only the edges of the supplied design certificate are in scope. -/
theorem cell_route :
    connects "VN:monitor" "CN:open_cell" cellPath = true := by decide

/-- Conditional on deliveries of this configuration, not on its customs label.
Inventory, approved substitutes and other designs must be budgeted explicitly. -/
theorem cells_needed {required : String × String → Prop} {units : String → ℕ}
    {buffer : String × String → ℕ} {capacity other order : ℕ}
    (keep : ∀ e ∈ cellPath, required e) (valid : Valid required units buffer)
    (served : Exposure.Fits capacity other order (units "VN:monitor")) :
    order - other - (cellPath.map buffer).sum ≤ units "CN:open_cell" :=
  input_floor cell_route keep valid served

/-- A zero-cell scenario still allows other designs and inherited stocks. -/
theorem cutoff {required : String × String → Prop} {units : String → ℕ}
    {buffer : String × String → ℕ} {capacity other order : ℕ}
    (keep : ∀ e ∈ cellPath, required e) (valid : Valid required units buffer)
    (stop : units "CN:open_cell" = 0) (tooFew : other + (cellPath.map buffer).sum < order) :
    ¬ Exposure.Fits capacity other order (units "VN:monitor") := by
  intro served
  have h := cells_needed keep valid served
  omega

/-- Sharpness for the relaxed network only. Let the stock budget be freely
placed, even entirely in finished goods. Additional operational constraints
may rule out this witness. The capacity parameter is the full order. -/
theorem cutoff_iff (required : String × String → Prop) (keep : ∀ e ∈ cellPath, required e)
    (order other stock : ℕ) :
    (∃ units buffer, Valid required units buffer ∧ units "CN:open_cell" = 0 ∧
      (cellPath.map buffer).sum ≤ stock ∧ Exposure.Fits order other order (units "VN:monitor")) ↔
    order ≤ other + stock := by
  constructor
  · rintro ⟨units, buffer, valid, stop, budget, served⟩
    by_contra h
    exact cutoff keep valid stop (by omega : other + (cellPath.map buffer).sum < order) served
  · intro enough
    let units := fun p : String => if p = "VN:monitor" then order - other else 0
    let buffer := fun e : String × String => units e.1
    refine ⟨units, buffer, ?_, ?_, ?_, ?_⟩
    · intro e _
      exact Nat.le_add_left _ _
    · simp +decide [units]
    · simp +decide [cellPath, buffer, units]
      omega
    · rw [Exposure.interval]
      simp [units]

/-- Relaxed one-module allocation. No assignment of an HS code to the ruling. -/
def room (itemCount kg : ℕ) : ℕ := min itemCount (kg * 1000 / minimumGrams)

/-- Every integer attribution from zero to the whole gain fits these two totals.
The alternative pool is left unrestricted up to the entire gain. -/
theorem driver_range (x : ℕ) :
    Exposure.Fits (room driverUnits driverKg) gain gain x ↔ x ≤ gain := by
  rw [Exposure.interval]
  have h : gain ≤ room driverUnits driverKg := by decide
  omega

/-- How many additional monitors must be covered outside the no-driver pool?
The threshold assumes the scenario mass floor and admits equality. -/
theorem outside_threshold (other : ℕ) :
    (∃ x, Exposure.Fits (room plainUnits plainKg) other gain x) ↔ 5861329 ≤ other := by
  rw [Exposure.possible]
  have h : room plainUnits plainKg = 1125572 := by decide
  have g : gain = 6986901 := by decide
  omega

end Studies.Monitor
