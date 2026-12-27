import ResearchLab.Economics.CrossBorder
import Mathlib.Tactic.NormNum

namespace Studies.Payments
open ResearchLab.CrossBorder ResearchLab.Exposure

/-- US receipts and payments in calendar 2025, current USD millions.
A cut of 999 means 999 thousandths. Loss is then in USD thousands. -/
theorem american (a b : ℝ) (ha : 0 ≤ a ∧ a ≤ 1) (hb : 0 ≤ b ∧ b ≤ 1) :
    23612364 ≤ loss 49662 7845 57197 18181 a b 999 999 ∧
    loss 49662 7845 57197 18181 a b 999 999 ≤ 98914986 := by
  have h := bounds 49662 7845 57197 18181 a b 999 999
    (by norm_num) (by norm_num) ha hb (by norm_num) (by norm_num)
  norm_num at h
  exact h

theorem extremes :
    loss 49662 7845 57197 18181 0 0 999 999 = 80752167 ∧
    loss 49662 7845 57197 18181 0 1 999 999 = 98914986 ∧
    loss 49662 7845 57197 18181 1 0 999 999 = 23612364 ∧
    loss 49662 7845 57197 18181 1 1 999 999 = 41775183 ∧
    loss 49662 7845 57197 18181 0 0 0 999 = -25999974 := by
  norm_num [loss]

/-- Lower and upper multiples to three decimals, with both flows scaling
and with payments fixed. -/
theorem execution :
    11780 * (17494-10639 : ℕ) < 999 * (106859-26026 : ℕ) ∧
    999 * (106859-26026 : ℕ) < 11781 * (17494-10639 : ℕ) ∧
    4615 * 17494 < 999 * (106859-26026 : ℕ) ∧
    999 * (106859-26026 : ℕ) < 4616 * 17494 ∧
    1000 * (17494-10639 : ℕ) < 999 * (106859-26026 : ℕ) := by decide

theorem affiliated_execution (k : ℝ) (hk : 1 ≤ k) :
    ¬ (999/1000)*(57197-18181 : ℝ) ≤ (k-1)*(7560-9878) :=
  no_expansion _ _ _ (by norm_num) (by norm_num) hk

theorem share :
    0 < (2644-578 : ℕ) ∧ 20 * (2644-578 : ℕ) < (106859-26026 : ℕ) ∧
    (49662+57197 : ℕ) = 106859 ∧ (7845+18181 : ℕ) = 26026 ∧
    (9934+7560 : ℕ) = 17494 ∧ (761+9878 : ℕ) = 10639 := by decide

/-- The US counterparty is in Ireland. The unlinked worldwide total
sets a ceiling on the unlinked part of these receipts. -/
theorem rights (x : ℕ) :
    Fits (55477-12048) 12048 24170 x ↔ 12122 ≤ x ∧ x ≤ 24170 := by
  rw [interval]
  omega

theorem rights_rounded (irish free linked other : ℝ)
    (hi : 24170 - 1/2 ≤ irish) (hf : free ≤ 12048 + 1/2)
    (split : linked + other = irish) (part : other ≤ free) :
    12121 ≤ linked ∧ irish/2 < linked := by constructor <;> linarith

/-- Majority of outside-host Information supply by US majority-owned affiliates
worldwide. Sector and country bounds are rounded independently. -/
theorem majority (sector host here away world : ℝ)
    (hi : 241330 - 1/2 ≤ sector) (hh : host ≤ 68526 + 1/2)
    (hw : world ≤ 342645 + 1/2) (split : here+away = sector) (fit : here ≤ host) :
    172803 ≤ away ∧ world < 2*away := by
  have h := nonlocal_floor _ _ _ _ split fit
  constructor <;> linarith

/-- Host and non-host supply, each split into affiliated and unaffiliated.
One tick is USD 100,000. -/
structure Quad where
  ha : ℕ
  hu : ℕ
  ea : ℕ
  eu : ℕ

def Quad.add (a b : Quad) : Quad :=
  ⟨a.ha+b.ha,a.hu+b.hu,a.ea+b.ea,a.eu+b.eu⟩

def Quad.total (q : Quad) := q.ha+q.hu+q.ea+q.eu
def Quad.away (q : Quad) := q.ea+q.eu
def Quad.row (q : Quad) := [q.ha,q.hu,q.ea,q.eu]
def Quad.margins (q : Quad) :=
  [q.total,q.ha+q.ea,q.hu+q.eu,q.ha+q.hu,q.ha,q.hu,q.away,q.ea,q.eu]

structure Sector where
  pub : Quad
  other : Quad
  rest : Quad

def Sector.add (a b : Sector) : Sector :=
  ⟨a.pub.add b.pub,a.other.add b.other,a.rest.add b.rest⟩

def Sector.row (s : Sector) := s.pub.row ++ s.other.row ++ s.rest.row
def Sector.info (s : Sector) := s.pub.add s.other
def Sector.all (s : Sector) := s.info.add s.rest

def margins : List ℕ :=
  [2453545,426084,2027461,1676539,139189,1537351,777005,286895,490110,
   685642,97030,588612,342997,27807,315190,342645,69223,273422,
   158357,9097,149260,98544,1520,97024,59814,7578,52236,
   316469,66787,249682,68526,16437,52089,247943,50350,197593]

def fitsMargins (ireland others : Sector) : Bool :=
  let w := ireland.add others
  let v := w.all.margins ++ w.info.margins ++ w.pub.margins ++ ireland.all.margins
  decide (v.length = margins.length) &&
  (v.zip margins).all (fun (a,b) => decide (a < 10*b+5 ∧ 10*b < a+5)) &&
  decide (ireland.info.total = 2413300 ∧ ireland.pub.total = 380260)

def h1 : Sector :=
  ⟨⟨0,380260,0,0⟩,⟨164370,140630,503500,1224540⟩,⟨0,0,0,751390⟩⟩
def h2 : Sector :=
  ⟨⟨15197,589980,75776,522360⟩,⟨98503,2041030,112954,987320⟩,
    ⟨1113816,12221607,2176722,1415491⟩⟩
def e1 : Sector :=
  ⟨⟨0,0,0,380260⟩,⟨164370,520890,503500,844280⟩,⟨0,0,0,751390⟩⟩
def e2 : Sector :=
  ⟨⟨15197,970240,75776,142100⟩,⟨98503,1660770,112954,1367580⟩,
    ⟨1113816,12221607,2176722,1415491⟩⟩

theorem publishers :
    fitsMargins h1 h2 = true ∧ h1.pub.away = 0 ∧
    fitsMargins e1 e2 = true ∧ e1.pub.away = 380260 := by decide

def comparison : List (String × List Nat) :=
  [("global",[106859,26026,17494,10639]), ("affiliated",[57197,18181,7560,9878]),
   ("external",[49662,7845,9934,761]), ("mainland",[2644,578,159,27]),
   ("royalty",[55477,12048,24170,12122,24170]),
   ("host",[316469,68526,247943,241330,38026,342645]), ("rates",[1000,999]),
   ("corners",[80752167,98914986,23612364,41775183]), ("margins",margins),
   ("host_table",h1.row ++ h2.row), ("elsewhere_table",e1.row ++ e2.row)]

end Studies.Payments
