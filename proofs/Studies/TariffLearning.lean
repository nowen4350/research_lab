import ResearchLab.Information.Experiment
import Mathlib.Tactic.NormNum
import Mathlib.Data.Finset.Insert

/-! Ten-decimal averages from bargaining-results.json. Each round returns
only the listing indicator. We compare two persistent reward rules and
another process that independently redraws the rule for every decision. -/
namespace Studies.TariffLearning

open ResearchLab.Experiment ResearchLab.JointMove

inductive Rule where
  | responsive | frozen | redraw
  deriving DecidableEq

open Rule

instance : Fintype Rule where
  elems := {responsive, frozen, redraw}
  complete := by intro s; cases s <;> simp

def blend (r f : ℚ) : Rule → ℚ
  | responsive => r
  | frozen => f
  | redraw => (19*r + f)/20

def report (r f : Chance) : Rule → Chance
  | responsive => r
  | frozen => f
  | redraw => ⟨(19*r.p + f.p)/20, by linarith [r.lo, f.lo], by linarith [r.hi, f.hi]⟩

/-- Expected gains relative to delay at b = 0.006. The redrawn version has
the same one-round marginal means as the 95/5 mixture of the fixed rules. -/
def game : Environment Rule where
  waiting := ⟨5809604698 / 10000000000, by norm_num, by norm_num⟩
  signal := report ⟨6500921216 / 10000000000, by norm_num, by norm_num⟩
    ⟨5897933258 / 10000000000, by norm_num, by norm_num⟩
  rival := report ⟨5581191091 / 10000000000, by norm_num, by norm_num⟩
    ⟨5780292508 / 10000000000, by norm_num, by norm_num⟩
  gain := blend (-12398805 / 10000000000) (121499353 / 10000000000)
  alternative := blend (-5077570 / 10000000000) (-59210845 / 10000000000)

def rate : Chance := ⟨66367139 / 200995986, by norm_num, by norm_num⟩
def coin : Chance := ⟨3558292633441127 / 5385153880000000, by norm_num, by norm_num⟩

theorem imitation : Simulation game rate coin := by
  constructor <;> intro s <;> cases s <;> norm_num [game, rate, coin, report, blend]

/-- A plan attains the value and no deterministic history plan can beat it.
The weights need not sum to one. -/
theorem compressed (n : ℕ) (w : Rule → ℚ) (hw : ∀ s, 0 ≤ w s) :
    (∃ p : Plan n, value game p w = solve game n w) ∧
    ∀ p : Plan n, value game p w ≤ solve game n w :=
  ⟨attain game n w, fun p => upper game imitation p hw⟩

/-- No plan can turn the single-period loss into a gain under fresh,
unobserved redraws. This also supplies the reset hypothesis of cutoff. -/
theorem redraw_loss {n : ℕ} (p : Plan n) : payoff game p redraw ≤ 0 := by
  induction p with
  | done => exact le_refl _
  | act m y z hy hz =>
    cases m with
    | wait => exact mix_bound game.waiting hy hz
    | test =>
      have bad : game.gain redraw ≤ 0 := by norm_num [game, blend]
      exact add_nonpos bad (mix_bound _ hy hz)
    | other =>
      have bad : game.alternative redraw ≤ 0 := by norm_num [game, blend]
      exact add_nonpos bad (mix_bound _ hy hz)

/-- At a given persistence weight, combine a plan's state payoffs. -/
def combined (g h w : ℚ) := w * g + (1 - w) * h

/-- A zero upper bound at a candidate weight c, nonpositive performance
under immediate redrawing, and one plan tying there with positive fixed-rule
value certify the exact cutoff for *all* plans. -/
theorem cutoff {P : Type} (g h : P → ℚ) (c : ℚ) (hc : 0 < c)
    (reset : ∀ p, h p ≤ 0)
    (bound : ∀ p, combined (g p) (h p) c ≤ 0)
    (best : P) (tie : combined (g best) (h best) c = 0) (good : 0 < g best)
    (w : ℚ) (hw : 0 ≤ w) :
    (∃ p, 0 < combined (g p) (h p) w) ↔ c < w := by
  unfold combined at *
  constructor
  · rintro ⟨p, hp⟩
    by_contra! hle
    have t := mul_nonpos_of_nonneg_of_nonpos hw (bound p)
    have u := mul_nonpos_of_nonneg_of_nonpos (sub_nonneg.mpr hle) (reset p)
    linarith [mul_pos hc hp]
  · intro hlt
    exact ⟨best, by linarith [mul_pos (sub_pos.mpr hlt) (sub_pos.mpr (lt_of_le_of_lt (reset best) good))]⟩

/-- Replace both report probabilities for each move by their midpoint.
The gains are unchanged. -/
def pooled : Environment Rule := { game with
  signal := fun _ => ⟨12398854474 / 20000000000, by norm_num, by norm_num⟩
  rival := fun _ => ⟨11361483599 / 20000000000, by norm_num, by norm_num⟩ }

theorem pooled_imitation : Simulation pooled rate coin := by
  constructor <;> intro s <;> cases s <;> norm_num [pooled, game, rate, coin, blend]

/-- When signal probabilities coincide and the expected test gain is
nonpositive, the larger three-action tree cannot improve on delay. -/
theorem no_gain {n : ℕ} (p : Plan n) (w : Rule → ℚ)
    (hw : ∀ s, 0 ≤ w s) (loss : reward pooled w ≤ 0) : value pooled p w ≤ 0 := by
  apply (upper pooled pooled_imitation p hw).trans
  exact le_of_eq (silent pooled (pooled.signal responsive) (fun _ => rfl) n w loss)

end Studies.TariffLearning
