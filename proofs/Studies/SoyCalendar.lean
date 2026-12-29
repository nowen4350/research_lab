import ResearchLab.Economics.CalendarFlow
import Mathlib.Tactic.NormNum

/-! A conditional statement about *receipts*. No transfer from inspections.
Units are kg, March 10–31 and September 1–5 included. -/
namespace Studies.SoyCalendar

abbrev Groups := ℕ × ℕ × ℕ
abbrev Year := Groups × Groups × Groups

/-- March, April–August, September. Column order is US, Brazil, remainder.
CheckSoyCalendar compares all 18 figures to the public table. -/
def prior : Year :=
  ((2179490000,3022410000,338039230), (5698315000,43807570000,2397398300),
    (1711510000,8444670000,1214169490))

def current : Year :=
  ((2436000000,951000000,116000000), (5233000000,48200000000,2770000000),
    (0,10959000000,1909000000))

structure Split where
  x : ℝ
  y : ℝ
  left : 0 ≤ x
  right : x ≤ 1
  left' : 0 ≤ y
  right' : y ≤ 1
  down : x ≤ y + 1/20
  up : y ≤ x + 1/20

structure Dates where
  us : Split
  br : Split
  rest : Split
  septUS : Split
  septBR : Split
  septRest : Split

noncomputable def change (r : Split) (a b : ℕ) : ℝ := b*r.y - a*r.x

noncomputable def usChange (z : Dates) : ℝ :=
  (current.2.1.1 : ℝ) - prior.2.1.1 + change z.us prior.1.1 current.1.1 +
    change z.septUS prior.2.2.1 current.2.2.1

noncomputable def total (z : Dates) : ℝ :=
  usChange z + ((current.2.1.2.1 : ℝ) - prior.2.1.2.1) +
    ((current.2.1.2.2 : ℝ) - prior.2.1.2.2) +
    change z.br prior.1.2.1 current.1.2.1 + change z.rest prior.1.2.2 current.1.2.2 +
    change z.septBR prior.2.2.2.1 current.2.2.2.1 +
    change z.septRest prior.2.2.2.2 current.2.2.2.2

/-- The US sign is fixed under five points of drift. -/
theorem us_fall (z : Dates) : usChange z ≤ -99830500 := by
  norm_num [usChange, prior, current, change]
  linarith [z.us.up, z.us.right', z.septUS.left]

/-- Earlier US and later Brazilian shares of their September national
receipts in the first five days. The rest of the calendar is free. -/
noncomputable def floorKg (u v : ℝ) : ℝ :=
  -701018009/2 + 1711510000 * (1-u) + 2514330000*v

theorem conditioned (z : Dates) :
    floorKg z.septUS.x z.septBR.y ≤ total z := by
  norm_num [floorKg, total, usChange, prior, current, change]
  linarith [z.us.down,z.us.left',z.br.down,z.br.right,z.rest.down,z.rest.right,
    z.septBR.down,z.septRest.down,z.septRest.left']

private noncomputable def early : Split :=
  ⟨1/20, 0, by norm_num, by norm_num, le_rfl, by norm_num, by norm_num, by norm_num⟩

private noncomputable def late : Split :=
  ⟨1,19/20, by norm_num, le_rfl, by norm_num, by norm_num, by norm_num, by norm_num⟩

/-- The strict negative side has a simultaneous witness in all six cells.
A zero monthly amount can be assigned an arbitrary share. -/
theorem shortfall_iff (u v : ℝ) (hu : 0 ≤ u) (hu' : u ≤ 1) (hv : 0 ≤ v) (hv' : v ≤ 1) :
    (∃ z : Dates, z.septUS.x = u ∧ z.septBR.y = v ∧ usChange z < 0 ∧ total z < 0) ↔
    floorKg u v < 0 := by
  constructor
  · rintro ⟨z, rfl, rfl, _, loss⟩
    exact lt_of_le_of_lt (conditioned z) loss
  · intro h
    have vSmall : v + 1/20 ≤ 1 := by
      unfold floorKg at h
      linarith
    let us : Split := ⟨u,u,hu,hu',hu,hu',by linarith,by linarith⟩
    let br : Split := ⟨v+1/20,v,by linarith,vSmall,hv,hv',le_rfl,by linarith⟩
    let z : Dates := ⟨early,late,late,us,br,early⟩
    refine ⟨z,rfl,rfl,by linarith [us_fall z],?_⟩
    have e : total z = floorKg u v := by
      norm_num [total, z, usChange, prior, current, change, early, late, us, br, floorKg]
      ring
    exact e ▸ h

end Studies.SoyCalendar
