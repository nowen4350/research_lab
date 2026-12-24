import ResearchLab.Economics.Launch
import ResearchLab.Economics.Incidence

/-! Join one deadline-limited project to a distribution of its residuals.
A line reaches its maximum feasible output, buyers take all accepted units,
and the license remains payable in both periods. A margin is net of costs
outside this boundary, excluding the one-time license payment. -/

namespace ResearchLab.Bilateral

open Launch Incidence

structure Project where
  line : Line
  deadline : Nat
  budget : Nat
  design : Nat
  fee : Nat
  lower : Nat
  cut : lower ≤ fee

def units (p : Project) (f : Nat) : Nat :=
  make p.line p.deadline p.budget p.design f

def gain (p : Project) : Nat := units p p.lower - units p p.fee

def spare (p : Project) : Nat :=
  timely p.line p.deadline p.design - units p p.fee

def financed (p : Project) : Nat :=
  affordableUnits p.line p.budget p.lower - affordableUnits p.line p.budget p.fee

/-- An unchanged calendar can absorb only its unfilled timely slots. -/
theorem physical (p : Project) :
    units p p.lower = units p p.fee + min (spare p) (financed p) := by
  have := cheaper p.line p.budget _ _ p.cut
  unfold spare financed units make
  omega

theorem gained (p : Project) : gain p = min (spare p) (financed p) := by
  unfold gain
  rw [physical]
  omega

/-- One selected group's receipts. b, v and w are that group's buyer,
vendor and payroll shares for this project. -/
def receipts (p : Project) (margin b v w : ℝ) (f : Nat) (payroll : ℝ) : ℝ :=
  b * margin * (units p f : ℝ) + account b v w f payroll

def change (p : Project) (margin b v w before after : ℝ) : ℝ :=
  receipts p margin b v w p.lower after - receipts p margin b v w p.fee before

def saving (p : Project) : ℝ := (p.fee : ℝ) - p.lower

theorem split (p : Project) (m b v w before after : ℝ) :
    change p m b v w before after =
      b*m*(gain p : ℝ) + (b-v)*saving p + (v-w)*(before-after) := by
  unfold change receipts saving
  rw [physical, gained, Nat.cast_add]
  have d := difference b v w p.fee p.lower before after
  linarith

/-- Complementary shares allocate the entire output contribution once. -/
theorem conserve (p : Project) (m b v w before after : ℝ) :
    change p m b v w before after +
    change p m (1-b) (1-v) (1-w) before after = m * gain p := by
  rw [split,split]
  ring

/-- Two buying regions. Each owns its local project. Region A also has
all vendor and payroll receipts from both. Sales to final customers cross
the boundary of this partial account. No wage-saving assumption is needed. -/
def regionA (a b : Project) (ma mb a₀ a₁ b₀ b₁ : ℝ) : ℝ :=
  change a ma 1 1 1 a₀ a₁ + change b mb 0 1 1 b₀ b₁

def regionB (a b : Project) (ma mb a₀ a₁ b₀ b₁ : ℝ) : ℝ :=
  change a ma 0 0 0 a₀ a₁ + change b mb 1 0 0 b₀ b₁

theorem receipts_iff (a b : Project) (ma mb a₀ a₁ b₀ b₁ : ℝ) :
    regionA a b ma mb a₀ a₁ b₀ b₁ > regionB a b ma mb a₀ a₁ b₀ b₁ ↔
    2 * saving b < ma * (min (spare a) (financed a) : Nat) -
      mb * (min (spare b) (financed b) : Nat) := by
  unfold regionA regionB
  simp only [split, gained]
  constructor <;> intro <;> linarith

/-- Relax the assumption of concentrated vendor ownership. If wage and
vendor shares coincide for each project, payroll changes still cancel.
The first region's comparison is affine in both of those shares. -/
theorem shares (a b : Project) (ma mb x y a₀ a₁ b₀ b₁ : ℝ) :
    change a ma 1 x x a₀ a₁ + change b mb 0 y y b₀ b₁ -
      (change a ma 0 (1-x) (1-x) a₀ a₁ + change b mb 1 (1-y) (1-y) b₀ b₁) =
    ma * gain a - mb * gain b + 2*(1-x)*saving a - 2*y*saving b := by
  simp only [split]
  ring

end ResearchLab.Bilateral
