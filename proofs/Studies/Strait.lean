import ResearchLab.Economics.Relief
import ResearchLab.Economics.SupportRisk
import ResearchLab.Economics.Exposure
import Mathlib.Tactic.NormNum

namespace Studies.Strait

open ResearchLab.Crisis ResearchLab.SupportRisk ResearchLab.Exposure

/-- Illustrative payoffs, not scores of any government. A settlement
    brings benefit eight at cost three if accepted. -/
def exampleGame : Game := ⟨4,2,2,8,3,3,4⟩

/-- A small increase in cost flips the backing decision. Depending
    on the local actor it can turn on force, sustain a bargain or
    switch from waiting to a bargain. Ties favor backing and holding. -/
theorem three_responses :
    outcome exampleGame 4 2 = 0 ∧ outcome exampleGame 5 2 = 2 ∧
    outcome exampleGame 4 5 = 1 ∧ outcome exampleGame 5 5 = 1 ∧
    outcome exampleGame 4 3 = 0 ∧ outcome exampleGame 5 3 = 1 := by decide

/-- The converse switch also occurs. Pressure can replace force. -/
theorem agreed_instead :
    outcome exampleGame 5 2 = 2 ∧ outcome exampleGame 5 3 = 1 := by decide

theorem values (q : ℝ) :
    peaceful (fromGame exampleGame 3) q = 5-8*q ∧
    armed (fromGame exampleGame 3) q = 3-4*q := by
  have hd : claim exampleGame (exampleGame.resolve+1) 3 = 5 := by decide
  have he : claim exampleGame exampleGame.resolve 3 = -3 := by decide
  simp only [peaceful,armed,fromGame,hd,he]
  norm_num [exampleGame]
  constructor <;> ring

/-- A nonempty interior region in which choosing *before* learning
    the response changes the choice. No sample frequency is implied. -/
theorem middle (q : ℝ) :
    Escalate (fromGame exampleGame 3) q ↔ 1/2 < q ∧ q < 3/4 := by
  unfold Escalate
  rw [(values q).1,(values q).2,max_lt_iff]
  constructor <;> rintro ⟨_,_⟩ <;> constructor <;> linarith

/-- A quote exercise only. Two binary event prices interpreted as
    marginal counts on one 10,000-point grid leave their overlap free. -/
theorem overlap (x : ℕ) : Table 10000 650 1000 x ↔ x ≤ 650 := by
  rw [joint _ _ _ _ (by decide),interval]
  omega

/-- Monotone cumulative endpoints alone. Every intermediate cumulative
    count is realizable by splitting the increment across two bins. -/
theorem end_2030 (x : ℕ) :
    (∃ a b : ℕ, 1480+a=x ∧ x+b=2500) ↔ 1480 ≤ x ∧ x ≤ 2500 := by
  constructor
  · rintro ⟨a,b,_,_⟩
    omega
  · intro h
    exact ⟨x-1480,2500-x,by omega⟩


/-! Continuation values from the existing crisis game. The receiver's
    resolve already includes its valuation of downstream events. The
    continuation benefits are in the sender's own payoff units. -/

namespace ConditionalPressure

open ResearchLab.Relief

def best (e p : ℤ) : ℤ :=
  utility (claim exampleGame e p) (conflict exampleGame e) (outcome exampleGame e p)

/-- Select continuation histories only. The costs 4 and 5 in the crisis game
    distinguish backing from non-backing and are not additional payments. -/
def caseGame (p : ℤ) : ResearchLab.Relief.Game :=
  ⟨4,9,5,2,best 4 p,best 5 p,3,-1⟩

theorem values :
    (best 4 2,best 5 2) = (0,3) ∧ (best 4 3,best 5 3) = (0,5) ∧
      (best 4 5,best 5 5) = (5,5) := by decide

/-- Even when a conditional offer could change support, it may not be made. -/
theorem cost_limit (p c : ℤ) :
    changes { caseGame p with entry := c } ↔ c < best 5 p - best 4 p := by
  rw [changes_iff _ (by change (0:ℤ) ≤ 4; decide) (by change (0:ℤ) ≤ 5; decide)]
  simp [caseGame]

theorem different_paths :
    (starts (caseGame 2),finalSupport (caseGame 2),outcome exampleGame 5 2) = (true,false,2) ∧
    (starts (caseGame 3),finalSupport (caseGame 3),outcome exampleGame 5 3) = (true,false,1) ∧
    (starts (caseGame 5),finalSupport (caseGame 5),outcome exampleGame 4 5) = (false,true,1) := by
  decide

/-- Holding continued pressure valuable even after withdrawal removes
    the incentive to change, although entry remains profitable. -/
theorem no_relief :
    let w := { caseGame 3 with keepDeclined := 1 }
    starts w = true ∧ supports w = true ∧ keeps w true = true ∧
      receiver w true = -10 ∧ receiver w false = -14 := by decide

theorem less_observed_loss :
    let w := caseGame 3
    starts w = true ∧ supports w = false ∧ keeps w false = false ∧
      receiver w false = -9 ∧ receiver w true = -10 := by decide

end ConditionalPressure

end Studies.Strait
