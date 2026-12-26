import ResearchLab.Economics.Combinations
import ResearchLab.Economics.MaterialBalance

/-! Purchased material lines in grams for additional appliances.
The two bills and the two compressor examples are separate comparisons. -/
namespace Studies.CoolingMix

def copper (a b : Nat) := 6070*a + 6790*b
def steel (a b : Nat) := 12480*a + 7230*b

def Fits (a b : Nat) : Prop :=
  copper a b ≤ 6400000000 ∧ steel a b ≤ 10000000000

theorem single (a b : Nat) (order : a + b = 1000000) :
    (copper a b ≤ 6400000000 ↔ 541667 ≤ a) ∧
    (steel a b ≤ 10000000000 ↔ a ≤ 527619) := by
  unfold copper steel
  omega

/-- Every feasible mix is bounded and every integer in the indicated
interval, with the complementary number of B units, attains the bound. -/
theorem best (a b : Nat) :
    (Fits a b → a + b ≤ 998700) ∧
    (a + b = 998700 → (Fits a b ↔ 529407 ≤ a ∧ a ≤ 529409)) := by
  unfold Fits copper steel
  omega

theorem attainable : Fits 529407 469293 := by unfold Fits copper steel; decide

theorem extra_copper (grams : Nat) :
    (∃ a b, a + b = 1000000 ∧ copper a b ≤ 6400000000 + grams ∧
      steel a b ≤ 10000000000) ↔ 10114320 ≤ grams := by
  unfold copper steel
  constructor
  · rintro ⟨a,b,h⟩
    omega
  · intro h
    exact ⟨527619,472381,by omega⟩

theorem extra_steel (grams : Nat) :
    (∃ a b, a + b = 1000000 ∧ copper a b ≤ 6400000000 ∧
      steel a b ≤ 10000000000 + grams) ↔ 73751750 ≤ grams := by
  unfold copper steel
  constructor
  · rintro ⟨a,b,h⟩
    omega
  · intro h
    exact ⟨541667,458333,by omega⟩

/-- Alternative scope for the same budget. The wire, already inside
electronics by weight, now also draws on the constrained copper supply. -/
def wired (a b : Nat) : Prop :=
  copper a b + 940*a + 1030*b ≤ 6400000000 ∧ steel a b ≤ 10000000000

theorem common_budget (a b : Nat) :
    (wired a b → a + b ≤ 888911) ∧
    (a + b = 888911 → (wired a b ↔ 680598 ≤ a ∧ a ≤ 680604)) := by
  unfold wired copper steel
  omega

theorem wire_witness : wired 680598 208313 := by unfold wired copper steel; decide

/- H320036 window and N352739 rooftop configurations. Assume a
hypothetical shared pool qualified across the models. No capacity data. -/
open ResearchLab.Combinations

theorem required (w t c k : Nat) (ok : CanBuild w t c k) :
    ∀ m, (m ≤ t ∧ w + m ≤ c ∧ t + (t-m) ≤ k) ↔
    2*t-k ≤ m ∧ m ≤ min t (c-w) := necessary _ _ _ _ ok

theorem stopped (w t k : Nat) :
    CanBuild w t 0 k ↔ w = 0 ∧ 2*t ≤ k := by
  rw [possible]
  omega

theorem doubled (w t c k : Nat) :
    CanBuild (2*w) (2*t) c k ↔
    2*w ≤ c ∧ 2*t ≤ k ∧ 2*(w+2*t) ≤ c+k := double _ _ _ _

open ResearchLab.MaterialBalance

inductive Element | Al | O | H | C
open Element

def hydrate : Stock Element := fun w => w Al + 3*(w O + w H)
def oxide : Stock Element := fun w => 2*w Al + 3*w O
def water : Stock Element := fun w => 2*w H + w O
def exhaust : Stock Element := fun w => w C + 2*w O

def calcine : Conversion Element :=
  ⟨fun w => 2 * hydrate w, fun w => oxide w + 3 * water w⟩

def reduce : Conversion Element :=
  ⟨fun w => 2 * oxide w + 3 * w C, fun w => 4 * w Al + 3 * exhaust w⟩

def net : Conversion Element :=
  ⟨fun w => 4 * hydrate w + 3 * w C, fun w => 6 * water w + 4 * w Al + 3 * exhaust w⟩

theorem calcination : Balanced calcine := by
  intro w
  simp only [calcine,hydrate,oxide,water]
  omega

theorem electrolysis : Balanced reduce := by
  intro w
  simp only [reduce,oxide,exhaust]
  omega

theorem combined : Balanced net := by
  have h := add _ _ (run _ calcination 2) electrolysis
  apply cancel _ _ h (fun w => 2 * oxide w) <;> intro w <;>
    simp only [combine,batch,calcine,reduce,net] <;> omega

/-- A million appliances at 3,300 g Al per item. If all metal comes
from oxide with at most the ideal yield, this lower bound follows. -/
theorem feed (grams : Nat) :
    3300000000 * 101961 ≤ grams * (2 * 26982) ↔ 6235106738 ≤ grams := by
  omega

/-- Choose the greatest number of A units allowed by steel. This minimizes
copper use among all steel-feasible million-unit orders. Inputs are grams. -/
def canComplete (cu st : Nat) : Bool :=
  let a := min 1000000 ((2770000000 + st) / 5250)
  decide (copper a (1000000 - a) ≤ 6400000000 + cu)

/-- A decision procedure for each pair of extra stocks, with integer quantities. -/
theorem canComplete_iff (cu st : Nat) :
    canComplete cu st = true ↔
    ∃ a b, a + b = 1000000 ∧ copper a b ≤ 6400000000 + cu ∧
      steel a b ≤ 10000000000 + st := by
  dsimp only [canComplete]
  rw [decide_eq_true_eq]
  unfold copper steel
  constructor
  · intro h
    let x := min 1000000 ((2770000000 + st) / 5250)
    exact ⟨x, 1000000 - x, by omega, h, by omega⟩
  · rintro ⟨a, b, order, hc, hs⟩
    omega

theorem copper_only (cu : Nat) :
    canComplete cu 0 = true ↔ 10114320 ≤ cu := by
  rw [canComplete_iff, Nat.add_zero, extra_copper]

/-- Additional lots of one tonne of copper and seven tonnes of steel.
The equivalence holds for every pair of nonnegative whole counts. -/
theorem lot_boundary (k j : Nat) :
    canComplete (1000000 * k) (7000000 * j) = true ↔ 11 ≤ k + j := by
  dsimp only [canComplete]
  rw [decide_eq_true_eq]
  unfold copper
  omega

end Studies.CoolingMix
