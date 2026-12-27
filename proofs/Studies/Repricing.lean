import ResearchLab.Economics.InvestmentShare
import Mathlib.Tactic.NormNum

namespace Studies.Repricing
open ResearchLab.InvestmentShare

def comparison : List (String × List Nat) := [
    ("coverage", [1287010, 926270, 715706, 3]),
    ("stocks", [1205413, 1287010, 751349, 637105, 38200461, 32647]),
    ("volumes", [1338831, 1469462, 857491, 726858, 2]),
    ("new", [4296704, 751349, 3388361, 637105]),
    ("split", [456846, 607069, 223095])]

/-- All the national workbooks are read in millions. The second identity
uses the fixed 2017 price series for the same asset. -/
theorem reconciliation :
    1287010 + 637105 + 32647 = 1205413 + 751349 ∧
    1469462 + 726858 + 2 = 1338831 + 857491 ∧
    456846 + 607069 + 223095 = 1287010 := by decide

/-- Uniform scale change holding the underlying quantity fixed. Every
positive fall hits a larger fraction of gross investment than stock. -/
theorem revaluation (x : ℝ) (fall : 0 < x) :
    x*1287010/38200461 < x*751349/4296704 ∧
    x*(751349-637105)/(4296704-3388361) < x*751349/4296704 ∧
    7/10*(x*1287010) < x*926270 := by
  refine ⟨?_, ?_, ?_⟩ <;> linarith

def accounts : List (String × List Nat) := [
    ("july", [260328, 9330, 10910, 1480, 1070, 520, 210, 120]),
    ("annual", [883970, 2086764, 6649359]),
    ("nine", [2872511, 6758300, 21269495]),
    ("earlier", [288229, 491109, 485186, 1410]),
    ("chnine", [334115, 1560]),
    ("cheleven", [395107, 1690])]

/-- S and T are a single component of the IP parent. The two reported
growth numbers refer to the same disjoint, additive classification. -/
theorem mix (S T I : ℝ) (growth : T-S = 107/1000 * S)
    (contrib : T-S = 52/1000 * I) :
    S = 52/107 * I ∧ T = 14391/26750 * I := by
  obtain ⟨a,b⟩ := recover (by norm_num : (0:ℝ) < 107/1000) growth contrib
  unfold weight at b
  constructor <;> linarith

/-- N is the other part of July cumulative IP, per unit of current
fixed investment. The sign and profit of that capital are unrestricted. -/
theorem other (u j t a g k : ℝ) (eq : a = (u-j)*t)
    (uj : 1475/10000 ≤ u) (jj : 0 ≤ j)
    (ts : 0 < t) (th : t ≤ 9335/10000)
    (amin : 115/10000 ≤ a) (gg : 1065/10000 ≤ g)
    (kp : 0 ≤ k) (kh : k ≤ 525/10000) :
    (19202:ℝ) < 260328*(u-weight g k*j) := by
  have comp := increasing (by norm_num : (0:ℝ) < 1065/10000) gg kp kh
  have lo := ResearchLab.InvestmentShare.floor eq uj jj ts th amin (by norm_num)
    comp (by unfold weight; norm_num) (by unfold weight; norm_num)
  unfold weight at *
  linarith

/-- CNY 100m. With just half of 19,202 retained, the most permissive
September composition still puts software below 12.78 percent. -/
theorem nine (S N I : ℝ) (sum : S+N=I)
    (ip : I ≤ 1565/10000*334115) (hs : 0 ≤ S) (hn : 9601 ≤ N) :
    S/334115 < 1278/10000 ∧ 1278/10000 < (2872511:ℝ)/21269495 := by
  have h := (envelope (r := 1) (a := 0) (b := 9601) sum ip (by linarith) (by linarith)).2
  constructor <;> linarith

/-- Losing half the nonsoftware carry by November no longer suffices.
Three quarters still does, using the same US comparison. -/
theorem eleven :
    1695/10000-(3:ℝ)/4*19202/395107 < 2872511/21269495 ∧
    (2872511:ℝ)/21269495 < 1695/10000-1/2*19203/395107 := by norm_num

end Studies.Repricing
