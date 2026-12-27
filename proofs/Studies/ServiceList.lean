import ResearchLab.Economics.ServiceMenus

/-! Each row is one version, with positive anonymous IDs for all
vendors within the stated price tolerance. No physical slot count is
observed. Both orderings optimize the number of versions served. -/
namespace Studies.ServiceList
open ResearchLab.ServiceMenus

set_option maxHeartbeats 3500000
set_option maxRecDepth 12000

def areas : List String := [
    "rest", "rest", "US", "US", "US", "CN", "US", "US", "CN",
    "US", "US", "rest", "SG", "US", "CN", "US", "US", "US",
    "US", "US", "US", "US", "US", "rest", "US", "SG", "US",
    "US", "US", "rest", "SG", "US", "US", "US", "rest", "US",
    "SG", "US", "US", "US", "US", "US"]

def menusC : Menus := [
    [1, 7, 22], [2, 10, 12, 14, 22], [3, 13, 19, 26, 38], [5], [5],
    [6, 9], [6, 38], [7, 11], [8], [9, 10, 11, 19, 34],
    [9, 12], [9, 26], [9, 26, 38], [9, 26, 38, 39], [9, 38],
    [10], [10], [10], [10, 38, 39], [10, 42],
    [11], [11], [11, 20], [13], [13, 15],
    [13, 19], [13, 27, 42], [13, 38], [18], [19, 26],
    [19, 33], [19, 38], [21, 25, 26], [23], [23, 35],
    [26], [26], [26], [26], [26],
    [26, 29], [26, 38], [28, 42], [31], [31],
    [31], [31], [31], [32], [33],
    [33], [33, 38], [35, 39], [37], [38],
    [38], [38], [38], [38], [38],
    [38], [38], [38], [38], [38, 39],
    [41]]

def menusU : Menus := [
    [4, 27, 36, 42], [4, 38], [11], [11, 17], [11, 19],
    [11, 42], [16, 19, 20, 38, 40], [17, 34, 38, 39], [20], [24, 42],
    [25], [25], [30], [33], [33],
    [33], [38], [38], [38], [38],
    [38], [38], [38]]

def together : Menus := menusC ++ menusU

def excluding (regions : List String) : Menus :=
  together.map fun row => row.filter fun id =>
    let label := areas[id-1]?.getD "unknown"
    label != "unknown" && !regions.contains label

def describe (rows : Menus) (c split : Nat) (plan cut : List Nat) : List Nat :=
  [rows.length, c, served plan, served (plan.take split), cut.length]

def cFirstPlan : List Nat := [
    1, 2, 3, 5, 5, 6, 6, 7, 8, 34, 12, 9, 9, 39, 38, 10, 10, 0, 39, 42, 11, 11, 20, 13, 15, 13, 27, 38, 18,
    19, 33, 19, 21, 23, 23, 26, 26, 0, 0, 0, 29, 0, 28, 31, 31, 0, 0, 0, 32, 33, 0, 0, 35, 37, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 41, 4, 4, 0, 17, 0, 42, 16, 17, 20, 24, 25, 25, 30, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0]
def cFirstCut : List Nat := [9, 10, 11, 13, 19, 26, 31, 33, 38, 39]
theorem cFirst_best : Best together 2 56 :=
  certified _ _ _ cFirstPlan cFirstCut (by decide +kernel)

def uFirstPlan : List Nat := [
    1, 2, 3, 5, 5, 6, 6, 7, 8, 34, 12, 9, 26, 39, 9, 10, 10, 0, 39, 42, 11, 0, 20, 13, 15, 19, 27, 13, 18,
    26, 0, 0, 21, 23, 23, 0, 0, 0, 0, 0, 29, 0, 28, 31, 31, 0, 0, 0, 32, 0, 0, 0, 35, 37, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 41, 4, 4, 11, 17, 19, 42, 16, 17, 20, 24, 25, 25, 30, 33, 33, 0, 38, 38, 0, 0, 0,
    0, 0]
def uFirstCut : List Nat := [9, 10, 11, 13, 19, 26, 31, 33, 38, 39]
theorem uFirst_best : Best together 2 56 :=
  certified _ _ _ uFirstPlan uFirstCut (by decide +kernel)

def onlyCPlan : List Nat := [
    1, 2, 3, 5, 5, 6, 6, 7, 8, 34, 12, 9, 9, 39, 38, 10, 10, 0, 39, 42, 11, 11, 20, 13, 15, 13, 27, 38, 18,
    19, 33, 19, 21, 23, 23, 26, 26, 0, 0, 0, 29, 0, 28, 31, 31, 0, 0, 0, 32, 33, 0, 0, 35, 37, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 41]
def onlyCCut : List Nat := [9, 10, 13, 19, 26, 31, 33, 38, 39]
theorem onlyC_best : Best menusC 2 45 :=
  certified _ _ _ onlyCPlan onlyCCut (by decide +kernel)

def onlyUPlan : List Nat := [
    4, 4, 11, 17, 19, 11, 16, 17, 20, 24, 25, 25, 30, 33, 33, 0, 38, 38, 0, 0, 0, 0, 0]
def onlyUCut : List Nat := [33, 38]
theorem onlyU_best : Best menusU 2 17 :=
  certified _ _ _ onlyUPlan onlyUCut (by decide +kernel)

def tightPlan : List Nat := [
    1, 2, 3, 5, 5, 6, 6, 7, 8, 9, 9, 9, 9, 9, 9, 10, 10, 10, 10, 10, 11, 11, 11, 13, 13, 13, 13, 13, 18,
    19, 19, 19, 21, 23, 23, 26, 26, 26, 26, 26, 26, 26, 28, 31, 31, 31, 31, 31, 32, 33, 33, 33, 35, 37, 38, 38, 38, 38,
    38, 38, 38, 38, 38, 38, 39, 41, 4, 4, 11, 11, 11, 11, 16, 17, 20, 24, 25, 25, 30, 33, 33, 33, 38, 38, 38, 38, 38,
    38, 0]
def tightCut : List Nat := [38]
theorem tight_best : Best together 16 88 :=
  certified _ _ _ tightPlan tightCut (by decide +kernel)

def fullPlan : List Nat := [
    1, 2, 3, 5, 5, 6, 6, 7, 8, 9, 9, 9, 9, 9, 9, 10, 10, 10, 10, 10, 11, 11, 11, 13, 13, 13, 13, 13, 18,
    19, 19, 19, 21, 23, 23, 26, 26, 26, 26, 26, 26, 26, 28, 31, 31, 31, 31, 31, 32, 33, 33, 33, 35, 37, 38, 38, 38, 38,
    38, 38, 38, 38, 38, 38, 39, 41, 4, 4, 11, 11, 11, 11, 16, 17, 20, 24, 25, 25, 30, 33, 33, 33, 38, 38, 38, 38, 38,
    38, 38]
def fullCut : List Nat := []
theorem full_best : Best together 17 89 :=
  certified _ _ _ fullPlan fullCut (by decide +kernel)

def withoutCSPlan : List Nat := [
    1, 2, 3, 5, 5, 0, 38, 7, 8, 34, 12, 0, 38, 39, 0, 10, 10, 0, 39, 42, 11, 11, 20, 0, 0, 19, 27, 0, 18,
    19, 33, 0, 21, 23, 23, 0, 0, 0, 0, 0, 29, 0, 28, 0, 0, 0, 0, 0, 32, 33, 0, 0, 35, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 41, 4, 4, 0, 17, 0, 42, 16, 17, 20, 24, 25, 25, 30, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0]
def withoutCSCut : List Nat := [10, 11, 19, 33, 38, 39]
theorem withoutCS_best : Best (excluding ["CN","SG"]) 2 44 :=
  certified _ _ _ withoutCSPlan withoutCSCut (by decide +kernel)

def withoutUSPlan : List Nat := [
    1, 2, 13, 0, 0, 6, 6, 0, 0, 9, 12, 26, 26, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 13, 15, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 35, 0, 0, 0, 0, 0, 0, 0, 0, 31, 31, 0, 0, 0, 0, 0, 0, 0, 35, 37, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, 30, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0]
def withoutUSCut : List Nat := [9, 13, 26, 31]
theorem withoutUS_best : Best (excluding ["US"]) 2 19 :=
  certified _ _ _ withoutUSPlan withoutUSCut (by decide +kernel)

def schedules : List (String × List Nat × List Nat) := [
    ("cFirst", cFirstPlan, cFirstCut),
    ("uFirst", uFirstPlan, uFirstCut),
    ("onlyC", onlyCPlan, onlyCCut),
    ("onlyU", onlyUPlan, onlyUCut),
    ("tight", tightPlan, tightCut),
    ("full", fullPlan, fullCut),
    ("withoutCS", withoutCSPlan, withoutCSCut),
    ("withoutUS", withoutUSPlan, withoutUSCut)]

def comparison : List (String × List Nat) := [
    ("cFirst", describe together 2 66 cFirstPlan cFirstCut),
    ("uFirst", describe together 2 66 uFirstPlan uFirstCut),
    ("onlyC", describe menusC 2 66 onlyCPlan onlyCCut),
    ("onlyU", describe menusU 2 0 onlyUPlan onlyUCut),
    ("tight", describe together 16 66 tightPlan tightCut),
    ("full", describe together 17 66 fullPlan fullCut),
    ("withoutCS", describe (excluding ["CN","SG"]) 2 66 withoutCSPlan withoutCSCut),
    ("withoutUS", describe (excluding ["US"]) 2 66 withoutUSPlan withoutUSCut)]

/-- In the two-slot scenario the two isolated maxima exceed the
joint maximum by six. Both priority endpoints are attained. -/
theorem rivalry :
    fits together cFirstPlan 2 = true ∧ fits together uFirstPlan 2 = true ∧
    served cFirstPlan = 56 ∧ served uFirstPlan = 56 ∧
    served (cFirstPlan.take 66) = 45 ∧ served (uFirstPlan.take 66) = 39 ∧
    served (uFirstPlan.drop 66) = 17 ∧ served (cFirstPlan.drop 66) = 11 ∧
    served onlyCPlan + served onlyUPlan = served cFirstPlan + 6 := by
  decide +kernel

theorem requires_seventeen (c : Nat) (p : List Nat)
    (h : fits together p c = true) (all : served p = 89) : 17 ≤ c := by
  have estimate := upper h tightCut
  have count : tightCut.length = 1 ∧ outside together tightCut = 72 := by decide +kernel
  unfold bound at estimate
  rw [count.1, count.2, Nat.one_mul] at estimate
  omega

/-- Remove the sole common supplier from every other menu. This
schedule uses at most ten slots at any of the other suppliers. -/
def independent := (together.filter (fun r => r != [38])).map (fun r => r.erase 38)

def basePlan : List Nat := [
    1, 2, 3, 5, 5, 6, 6, 7, 8, 9, 9, 9, 9, 9, 9, 10, 10, 10, 10, 10, 11, 11, 11, 13,
    13, 13, 13, 13, 18, 19, 19, 19, 21, 23, 23, 26, 26, 26, 26, 26, 26, 26, 28, 31, 31, 31, 31, 31,
    32, 33, 33, 33, 35, 37, 39, 41, 4, 4, 11, 11, 11, 11, 16, 17, 20, 24, 25, 25, 30, 33, 33, 33]

theorem separate :
    menusC.count [38] = 10 ∧ menusU.count [38] = 7 ∧
    independent.length = 72 ∧ fits independent basePlan 10 = true ∧
    served basePlan = 72 ∧ 38 ∉ basePlan := by
  decide +kernel

/-- j C versions and k U versions may use the remaining supplier.
These inequalities characterize their whole feasible range for a
saturated allocation of that block, at each uniform capacity 10–17. -/
theorem remaining (c j k : Nat) (lo : 10 ≤ c) (hi : c ≤ 17) :
    (j ≤ 10 ∧ k ≤ 7 ∧ j + k = c) ↔
      (c-7 ≤ j ∧ j ≤ 10 ∧ k = c-j) := by omega

end Studies.ServiceList
