import ResearchLab.Economics.ExclusiveOffer

/-! The three continuation games use exactly the earlier example. Now
the supplier can choose its own project. Hours, money and risk weights
do not come from the solar study. -/
namespace Studies.BackupMenu

open ResearchLab.Reservation ResearchLab.Relief ResearchLab.ExclusiveOffer

inductive Project where
  | none | bridge | shield
  deriving DecidableEq

open Project

def plan (loss benefit : ℤ) : Game := ⟨4,1,loss,3,0,6,benefit,-1⟩

def game (payer : ℤ) : Project → Game
  | .none => plan 7 5
  | .bridge => plan (3 + payer) 4
  | .shield => plan 1 2

/-- A unit of automation saves twice as much on the bridge in this
constructed example. Savings are scaled by the common denominator. -/
def uses (hits total payer saving : ℤ) (i : Project) : Plan :=
  let cost := if i = .none then 0 else 3
  let base := funding (game payer .none) (game payer i) cost 4 hits total 1
  let units := match i with
    | .none => 0
    | .bridge => 2
    | .shield => 1
  { base with gap := base.gap - units * saving }

def income (h t d x : ℤ) (i : Project) := -(uses h t d x i).gap

def gain (h t d x : ℤ) (i : Project) := (uses h t d x i).gain

def rank (h t d x : ℤ) := merit (income h t d x) (gain h t d x) 1

theorem baseline :
    changes (game 0 .none) ∧ persists (game 0 .bridge) = true ∧
    starts (game 0 .shield) = false := by unfold changes; decide

theorem payer :
    supports (game 1 .bridge) = true ∧ persists (game 1 .bridge) = true ∧
    value (game 1 .bridge) = -1 ∧ changes (game 2 .bridge) ∧
    persists (game 2 .bridge) = false := by unfold changes; decide

/-- When some other party pays the premium the two offers tie
throughout the example. The two fees can still be different. -/
theorem same_rank (h t : ℤ) :
    rank h t 0 0 .none = 0 ∧
    rank h t 0 0 .bridge = 5*h - 3*t ∧
    rank h t 0 0 .shield = 5*h - 3*t := by
  have c : value (game 0 .none) = -1 ∧ value (game 0 .bridge) = 0 ∧
      value (game 0 .shield) = 4 ∧ persists (game 0 .none) = false ∧
      persists (game 0 .bridge) = true ∧ persists (game 0 .shield) = false := by decide
  rcases c with ⟨a,b,e,f,g,i⟩
  simp [rank,merit,gain,income,uses,funding,a,b,e,f,g,i]
  omega

theorem indifference (h t : ℤ) (o : Project) :
    let r := income h t 0 0
    let v := gain h t 0 0
    payoff v 1 (offer r o .bridge) .bridge = payoff v 1 (offer r o .shield) .shield := by
  dsimp only
  rw [bill, bill]
  exact congrArg (· - 1 * income h t 0 0 o)
    ((same_rank h t).2.1.trans (same_rank h t).2.2.symm)

/-- At higher private cost of resistance the backup fails to avert
concession. No continuing pressure remains to pay a premium. -/
theorem concession (h t : ℤ) :
    rank h t 2 0 .bridge = -(3*t) := by
  have c : value (game 2 .none) = -1 ∧ value (game 2 .bridge) = -1 ∧
      persists (game 2 .bridge) = false := by decide
  rcases c with ⟨a,b,e⟩
  simp [rank,merit,gain,income,uses,funding,a,b,e]
  omega

/-- With one unit of the four charged to the buyer on continuation,
all payoffs reflect the new response. -/
theorem payoffs (h t x : ℤ) :
    income h t 1 x .none = 0 ∧ income h t 1 x .bridge = 4*h - 3*t + 2*x ∧
    income h t 1 x .shield = x - 3*t ∧
    gain h t 1 x .none = 0 ∧ gain h t 1 x .bridge = 0 ∧ gain h t 1 x .shield = 5*h := by
  have c : value (game 1 .none) = -1 ∧ value (game 1 .bridge) = -1 ∧
      value (game 1 .shield) = 4 ∧ persists (game 1 .none) = false ∧
      persists (game 1 .bridge) = true ∧ persists (game 1 .shield) = false := by decide
  rcases c with ⟨a,b,e,f,g,i⟩
  simp [gain,income,uses,funding,a,b,e,f,g,i]
  omega

theorem fallback (h t x : ℤ) (hx : x ≤ 3*t) (hb : 3*t ≤ 4*h + 2*x) :
    Best (income h t 1 x) .bridge ∧
    fee (income h t 1 x) .bridge .shield = 4*h + x := by
  obtain ⟨a,b,c,_⟩ := payoffs h t x
  constructor
  · intro j
    cases j <;> omega
  · unfold fee; omega

/-- Strict preference over both alternatives, including when the
unfunded supplier would prefer doing nothing. -/
theorem threshold (h t x : ℤ) :
    (rank h t 1 x .none < rank h t 1 x .shield ∧
      rank h t 1 x .bridge < rank h t 1 x .shield) ↔
      3*t < 5*h + x ∧ x < h := by
  obtain ⟨a,b,c,d,e,f⟩ := payoffs h t x
  simp only [rank,merit,a,b,c,d,e,f,one_mul]
  omega

/-- All dates are hypothetical. The stress weight is one and the
denominator is four. Fees rise even as both shortfalls fall. -/
theorem switch :
    Best (income 4 4 1 0) .bridge ∧ Best (income 4 4 1 5) .bridge ∧
    fee (income 4 4 1 0) .bridge .shield = 16 ∧
    fee (income 4 4 1 5) .bridge .shield = 21 ∧
    Best (rank 4 4 1 0) .shield ∧ Best (rank 4 4 1 5) .bridge ∧
    rank 4 4 1 0 .bridge < rank 4 4 1 0 .shield ∧
    rank 4 4 1 5 .shield < rank 4 4 1 5 .bridge := by
  unfold Best
  refine ⟨?_, ?_, by decide, by decide, ?_, ?_, by decide, by decide⟩ <;>
    intro j <;> cases j <;> decide

end Studies.BackupMenu
