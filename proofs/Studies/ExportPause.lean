import ResearchLab.Economics.QualifiedFlow

/-!
Conditional 180-day production ceilings. The input program multiplies the daily
quantities and available stock by a common integer scale for each order.
Changing one field changes the question. No axiom identifies a sale with a
physical input, or a promised delivery with an accepted one.
-/

namespace Studies.ExportPause

open ResearchLab.DatedSupply ResearchLab.QualifiedFlow

structure Order where
  delay : ℕ
  rate : ℕ
  ongoing : ℕ
  offer : ℕ
  inventory : ℕ
  scale : ℕ

namespace Order

def days (s : Order) :=
  phases s.delay (180 - s.delay) s.rate s.ongoing s.offer

def gap (s : Order) :=
  loss s.delay (180 - s.delay) s.rate s.ongoing s.offer s.inventory

def capacity (s : Order) := max s.inventory (total s.days)

/-- The allowed loss is measured in the same integer units as daily flows. -/
def Meets (s : Order) (allowed : ℕ) :=
  ∃ n, Possible s.capacity s.days s.inventory n ∧ n ≤ allowed

theorem test (s : Order) (allowed : ℕ) : s.Meets allowed ↔ s.gap ≤ allowed := by
  have h := sharp s.delay (180 - s.delay) s.rate s.ongoing s.offer s.inventory s.capacity
    (Nat.le_max_left _ _) (Nat.le_trans (enough_room s.days) (Nat.le_max_right _ _))
  constructor
  · rintro ⟨n, hn, le⟩
    exact Nat.le_trans (h.2 n hn) le
  · exact fun le => ⟨_, h.1, le⟩

def stamp (s : Order) : List ℕ :=
  [s.delay, 180 - s.delay, s.rate, s.ongoing, s.offer, s.inventory, s.scale, s.gap]

end Order

/-- GW. All incumbent wafers are usable, no scrap, one watt per watt.
Only previously published importer stocks count here. -/
def priority (wait : ℕ) : Order :=
  ⟨wait, 760366517757, 129273356050, 628441293950, 25636045815765, 12183517500000⟩

def proRata := { priority 0 with offer := 0 }

/-- Separate plant stock explains all of the unmet first-quarter balance. -/
def buffered : Order :=
  ⟨0, 1520733035514, 258546712100, 0, 132232147891305, 24367035000000⟩

theorem solar_deadline (wait : ℕ) (h : wait ≤ 180) :
    (priority wait).Meets 0 ↔ wait ≤ 40 := by
  rw [Order.test]
  simp only [Order.gap, priority, loss]
  omega

theorem solar_half :
    ¬ proRata.Meets (90 * proRata.rate) ∧ buffered.Meets (90 * buffered.rate) := by
  rw [Order.test, Order.test]
  decide

/-- Millions of cells. Qualifying the whole historical alternative flow
after the delay. In this illustration thirty days of input are on hand. -/
def fullAward (wait : ℕ) : Order :=
  ⟨wait, 780349508250, 0, 793922725211, 23410485247500, 136903422500⟩

def sharedAward : Order :=
  ⟨90, 1560699016500, 0, 793922725211, 46820970495000, 273806845000⟩

theorem battery_deadline (wait : ℕ) (h : wait ≤ 180) :
    (fullAward wait).Meets 0 ↔ wait ≤ 30 := by
  rw [Order.test]
  simp only [Order.gap, fullAward, loss]
  omega

/-- Total supply passes. The earliest missing day's output is irrecoverable. -/
theorem late_supply :
    let s := fullAward 31
    180 * s.rate ≤ s.inventory + 149 * s.offer ∧
    s.Meets s.rate ∧ ¬ s.Meets (s.rate - 1) := by
  dsimp only
  rw [Order.test, Order.test]
  decide

theorem half_award : ¬ sharedAward.Meets (90 * sharedAward.rate) := by
  rw [Order.test]
  decide

/-- Factory-day equivalents. These are single-input, direct-only tests.
Assume constant prices within the input group and that the China-specific
fraction of the order needs an irreplaceable variant. Credit 15 days
of prior departures and proportional opening stocks of that variant. -/
def vehicles : Order :=
  ⟨0, 11411106676962102, 9315836584700360, 0, 81149241240844675, 11411106676962102⟩

def petroleum : Order :=
  ⟨0, 497348371796, 444285395767, 0, 1284255430500, 497348371796⟩

theorem direct_ten_percent :
    ¬ vehicles.Meets (18 * vehicles.rate) ∧ petroleum.Meets (18 * petroleum.rate) := by
  rw [Order.test, Order.test]
  decide

/-- Tonnes of refined brown aluminum oxide, 2018 responding producers.
The two import readings both give these firms every ton of other supply. -/
def abrasives (ongoing : ℕ) : Order :=
  ⟨0, 2353645448693, ongoing, 0, 70609363460790, 9125000000⟩

theorem abrasive_third :
    let a := abrasives 1020100000000
    let b := abrasives 1167500000000
    ¬ a.Meets (60 * a.rate) ∧ ¬ b.Meets (60 * b.rate) := by
  dsimp only
  rw [Order.test, Order.test]
  decide

def certificates : List (String × Order) :=
  [("solar", proRata), ("solar_additional_stock", buffered), ("battery", sharedAward),
   ("solar_priority_40", priority 40), ("solar_priority_41", priority 41),
   ("solar_priority_90", priority 90), ("solar_priority_126", priority 126),
   ("battery_fast", fullAward 30), ("battery_one_day_late", fullAward 31),
   ("vehicles", vehicles), ("petroleum", petroleum),
   ("abrasive_census", abrasives 1020100000000), ("abrasive_yearbook", abrasives 1167500000000)]

end Studies.ExportPause
