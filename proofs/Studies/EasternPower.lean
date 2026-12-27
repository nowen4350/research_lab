import ResearchLab.Economics.Coincident
import Mathlib.Tactic.NormNum

/-! Annual and peak comparisons cover the five eastern areas in table 1-2.
The historical reports use multiple definitions. Assume aligned boundaries
only for the conditional installation experiment. Its unit is 100 kW. -/
namespace Studies.EasternPower
open Finset ResearchLab.Coincident

abbrev Site := Fin 5
abbrev Row := Site → ℝ

/-- Hypotheses about *possible* histories. The study separately checks five
complete synthetic histories that deliver the required concentration hours. -/
structure PeakEvidence (S : Row → Prop) : Prop where
  slack : ∀ r, S r → (∀ i ∈ (univ : Finset Site), 0 ≤ r i) ∧ 75700 ≤ ∑ i, r i
  concentration : Concentrates univ S
  binds : ∃ r, S r ∧ ∑ i, r i = 75700

/-- The first two inequalities quantify the source mismatch in MW and GWh.
Even a half unit of rounding on each entry cannot close the energy difference. -/
theorem inconsistency :
    (413588:ℕ) < 421000 ∧
    100*(8487+6780+3598+3331+1984) + 6*50 < (24186:ℕ)*100 ∧
    (135827:ℕ) + 10*(12334+6354+5433+4030) < 421000 ∧
    (14706+12334+6354+5433+4030:ℕ)*100 = 4210000 + 75700 := by decide

theorem guarantee {S : Row → Prop} (h : PeakEvidence S) {budget : ℝ} (hb : 0 ≤ budget) :
    IsGreatest {v : ℝ | ∃ b : Row, (∀ i ∈ (univ : Finset Site), 0 ≤ b i) ∧
      (∑ i, b i) ≤ budget ∧ Secures univ S b v}
      (min 75700 (budget / 5)) := by
  simpa using optimal h.slack h.concentration h.binds (by simp) (by norm_num) hb

theorem budget {S : Row → Prop} (h : PeakEvidence S) :
    IsGreatest {v : ℝ | ∃ b : Row, (∀ i ∈ (univ : Finset Site), 0 ≤ b i) ∧
      (∑ i, b i) ≤ 214285 ∧ Secures univ S b v} 42857 := by
  have hh := guarantee h (budget := 214285) (by norm_num)
  rwa [show min (75700:ℝ) (214285/5) = 42857 by norm_num] at hh

/-- Proportional installation's worst guarantee only needs its smallest site
to be identified. The larger upper estimate is obtained with another history. -/
theorem small_site {S : Row → Prop} (h : PeakEvidence S)
    {b : Row} (all : ∀ i, 20150 ≤ b i) (one : b 4 = 20150) :
    IsGreatest {v | Secures univ S b v} 20150 := by
  constructor
  · intro r hr
    obtain ⟨pos, lower⟩ := h.slack r hr
    exact ResearchLab.Coincident.floor pos (fun i _ => all i)
      (by norm_num) (le_trans (by norm_num) lower)
  · intro v hv
    have vmin := per_site h.concentration
      (fun i _ => le_trans (by norm_num) (all i)) hv 4 (mem_univ _)
    exact vmin.trans one.le

theorem all_slack {S : Row → Prop} (h : PeakEvidence S)
    {b : Row} (hb : ∀ i, 0 ≤ b i) (safe : Secures univ S b 75700) :
    (378500 : ℝ) ≤ ∑ i, b i := by
  have lower := capital h.concentration (fun i _ => hb i) safe le_rfl
  norm_num at lower
  exact lower

theorem choices :
    2*(20150:ℕ) < 42857 ∧ (73530:ℕ) > 42857 ∧
    (73530:ℕ) + 61670 + 31770 + 27165 + 20150 = 5 * 42857 := by decide

def comparison : List (String × List Nat) := [
    ("rules", [8, 8, 2, 6, 7, 7]),
    ("national", [9852100, 9854000, 1451000, 1487648, 137, 306]),
    ("regions", [14706, 12334, 6354, 5433, 4030, 8487, 6780, 3598, 3331, 1984, 42100, 24186, 413588, 4173370]),
    ("siting", [75700, 214285, 378500, 600, 73530, 42857, 75700, 61670, 42857, 75700, 31770, 42857, 75700, 27165, 42857, 75700, 20150, 42857, 75700, 75700, 75700, 75700]),
    ("totals", [8016, 2733570, 859710, 176, 21847816235, 8016, 2733570, 1051035, 633, 21652109480]),
    ("carry", [1, 0, 0, 1, 2476955, 3200000, 1, 7112940, 9600000, 1, 16210495, 62400000, 1, 0, 0, 1, 1492590, 3200000, 0, 10091350, 9600000, 1, 23491820, 62400000]),
    ("short", [4353, 4386, 69108650, 491350, 69108650, 29, 24636033, 10])]

end Studies.EasternPower
