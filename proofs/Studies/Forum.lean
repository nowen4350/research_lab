import ResearchLab.Economics.InsuranceSignal
import ResearchLab.Economics.Exposure
import Mathlib.Tactic.NormNum

/-! Taiwan survey response arithmetic and a separate hypothetical game. -/

namespace Studies.Forum
open ResearchLab.InsuranceSignal ResearchLab.Exposure

/-- Published shares of all respondents in basis points. Q11 support,
Q7 rejection, Q5 opposition. Treat each as rounded within five points. -/
def attend : Nat := 7180
def reject : Nat := 6420
def oppose : Nat := 8320
def shares : List Nat := [attend,reject,oppose]

theorem majority (a b x : Nat) (ha : attend - 5 ≤ a) (hb : reject - 5 ≤ b)
    (h : Table 10000 a b x) : a + 5 ≤ 2*x := by
  obtain ⟨ab,ac,rest,h1,h2,h3⟩ := h
  unfold attend at ha
  unfold reject at hb
  omega

theorem overlap (a b x : Nat) (ha : attend - 5 ≤ a) (hb : oppose - 5 ≤ b)
    (h : Table 10000 a b x) : 5490 ≤ x := by
  obtain ⟨ab,ac,rest,h1,h2,h3⟩ := h
  unfold attend at ha
  unfold oppose at hb
  omega

/-- The majority of engagement supporters need not be a majority of everyone. -/
theorem opposite : Table 10000 attend reject 3600 ∧ Table 10000 attend reject 6420 :=
  ⟨⟨3580,2820,0,by decide⟩, ⟨760,0,2820,by decide⟩⟩

/-- A positive change in economic surplus need not change participation.
Here x is the engagement rate of the less willing type, y the chance of
deferring insurance after engagement. Neither is a military probability. -/
theorem same_participation (x y x' y' : ℝ) :
    (Equilibrium (3/4) (1/2) x y ∧ Equilibrium (1/4) (1/2) x' y') ↔
    (x = 1/2 ∧ y = 3/4) ∧ (x' = 1/2 ∧ y' = 1/4) :=
  and_congr (mix (by norm_num) (by norm_num) (by norm_num) (by norm_num))
    (mix (by norm_num) (by norm_num) (by norm_num) (by norm_num))

end Studies.Forum
