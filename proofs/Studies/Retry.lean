import ResearchLab.Information.Retry
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.IntervalCases

/-!
One approved lot must arrive in time. A buyer selects one of two lines.
A second player chooses which line will be available without seeing the draw.
The conditional delivery rates on a match can vary with past unsuccessful rounds.
All rates and payoffs are exact illustrative probabilities.
-/
namespace Studies.Retry

open ResearchLab.JointMove ResearchLab.Retry

def constant (p : Chance) : Strategy := fun _ => p
def equalizer : Chance := ⟨2/5, by norm_num, by norm_num⟩
def fair : Chance := ⟨1/2, by norm_num, by norm_num⟩
def onlyB : Chance := ⟨0, by norm_num, by norm_num⟩
def best : Chance := ⟨3/10, by norm_num, by norm_num⟩
def cheap : Chance := ⟨1/4, by norm_num, by norm_num⟩

def weakest : Rates := fun _ i => if i then ⟨3/4, by norm_num, by norm_num⟩ else fair

def admissible (a : Rates) : Prop :=
  ∀ h, 3/4 ≤ (a h true).p ∧ 1/2 ≤ (a h false).p

theorem fixed_rates : admissible weakest := by
  intro h
  norm_num [weakest, fair]

theorem secure (a : Rates) (ha : admissible a) (q : Strategy) (h : History) :
    best.p ≤ now (a h) equalizer (q h) := by
  have H := mix_mono (q h) (a := best.p) (b := best.p)
    (c := equalizer.p * (a h true).p) (d := (1-equalizer.p) * (a h false).p)
    (by unfold best equalizer; dsimp; linarith [(ha h).1])
    (by unfold best equalizer; dsimp; linarith [(ha h).2])
  unfold now
  refine le_trans ?_ H
  unfold mix
  exact le_of_eq (by ring)

theorem uniform (a : Rates) (ha : admissible a) (q : Strategy) (h : History) :
    cheap.p ≤ now (a h) fair (q h) := by
  have H := mix_mono (q h) (a := cheap.p) (b := cheap.p)
    (c := fair.p * (a h true).p) (d := (1-fair.p) * (a h false).p)
    (by unfold cheap fair; dsimp; linarith [(ha h).1])
    (by unfold cheap fair; dsimp; linarith [(ha h).2])
  unfold now
  refine le_trans ?_ H
  unfold mix
  exact le_of_eq (by ring)

theorem block (p : Strategy) (h : History) :
    now (weakest h) (p h) equalizer ≤ best.p := by
  simp [now, weakest, mix, equalizer, best, fair]
  linarith

/-- Lower bound against every allocation and admissible rate path.
The matching upper bound fixes one legal stress for any buyer. -/
theorem value (n : ℕ) (h : History) :
    (∀ a, admissible a → ∀ q, curve best n ≤ play a (constant equalizer) q n h) ∧
    (∀ p, play weakest p (constant equalizer) n h ≤ curve best n) := by
  exact ⟨fun a ha q => ResearchLab.Retry.floor a _ q best (secure a ha q) n h,
         fun p => ceiling weakest p _ best (block p) n h⟩

theorem fair_worst (n : ℕ) (h : History) :
    play weakest (constant fair) (constant onlyB) n h = curve cheap n := by
  refine le_antisymm (ceiling _ _ _ cheap ?_ n h)
    (ResearchLab.Retry.floor _ _ _ cheap (uniform _ fixed_rates _) n h)
  intro h
  norm_num [constant, weakest, fair, cheap, now, mix, onlyB]

theorem curve_step (r : Chance) (n : ℕ) :
    curve r (n+1) = r.p + (1 - r.p) * curve r n := by
  unfold curve
  rw [pow_succ]
  ring

theorem ratio (k : ℕ) :
    4/5 ≤ curve best (8+k) ∧ 19/20 * curve best (8+k) ≤ curve cheap (8+k) := by
  induction k with
  | zero => norm_num [curve, best, cheap]
  | succ k ih =>
    rw [Nat.add_succ, curve_step best, curve_step cheap]
    have hb : best.p = 3/10 := rfl
    have hc : cheap.p = 1/4 := rfl
    rw [hb,hc]
    constructor <;> linarith [ih.1,ih.2]

/-- Every buyer, including any adaptive randomized rule, has a legal
stress under which its payoff times 95 percent is no more than the
fair coin's payoff in *any* admissible environment. -/
theorem ninety_five (n : ℕ) (hn : 8 ≤ n) (h : History) (a : Rates) (ha : admissible a)
    (p q : Strategy) :
    19/20 * play weakest p (constant equalizer) n h ≤ play a (constant fair) q n h := by
  obtain ⟨k,rfl⟩ := Nat.exists_eq_add_of_le hn
  exact relative _ _ _ _ _ _ cheap best (uniform a ha q) (block p)
    (8+k) h (19/20) (by norm_num) (ratio k).2

theorem early (n : ℕ) (hp : 0 < n) (hl : n < 8) (h : History) :
    play weakest (constant fair) (constant onlyB) n h < 19/20 * curve best n := by
  rw [fair_worst]
  interval_cases n <;> norm_num [curve, cheap, best]

theorem under_ninety (h : History) :
    play weakest (constant fair) (constant onlyB) 8 h < 9/10 := by
  rw [fair_worst]
  norm_num [curve, cheap]

/-- With probability 1−k neither line can deliver in a round. -/
theorem scaled_value (k : Chance) (n : ℕ) (h : History) :
    (∀ a, admissible a → ∀ q, curve (thin k best) n ≤ play (scaled k a) (constant equalizer) q n h) ∧
    (∀ p, play (scaled k weakest) p (constant equalizer) n h ≤ curve (thin k best) n) := by
  constructor
  · intro a ha q
    apply ResearchLab.Retry.floor
    intro t
    rw [scaled_now]
    exact mul_le_mul_of_nonneg_left (secure a ha q t) k.lo
  · intro p
    apply ceiling
    intro t
    rw [scaled_now]
    exact mul_le_mul_of_nonneg_left (block p t) k.lo

theorem scaled_fair (k : Chance) (n : ℕ) (h : History) :
    (∀ a, admissible a → ∀ q, curve (thin k cheap) n ≤ play (scaled k a) (constant fair) q n h) ∧
    play (scaled k weakest) (constant fair) (constant onlyB) n h = curve (thin k cheap) n := by
  have H (a : Rates) (ha : admissible a) (q : Strategy) :
      curve (thin k cheap) n ≤ play (scaled k a) (constant fair) q n h := by
    apply ResearchLab.Retry.floor
    intro t
    rw [scaled_now]
    exact mul_le_mul_of_nonneg_left (uniform a ha q t) k.lo
  refine ⟨H, le_antisymm (ceiling _ _ _ (thin k cheap) ?_ n h) (H _ fixed_rates _)⟩
  intro t
  rw [scaled_now]
  apply mul_le_mul_of_nonneg_left _ k.lo
  norm_num [constant, weakest, fair, cheap, now, mix, onlyB]

def nine_tenths : Chance := ⟨9/10, by norm_num, by norm_num⟩

theorem delay :
    curve (thin nine_tenths cheap) 8 < 19/20 * curve (thin nine_tenths best) 8 ∧
    19/20 * curve (thin nine_tenths best) 9 ≤ curve (thin nine_tenths cheap) 9 := by
  norm_num [curve, thin, nine_tenths, cheap, best]

end Studies.Retry
