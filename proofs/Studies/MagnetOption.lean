import ResearchLab.Information.SlotOption
import ResearchLab.Economics.ExtraStock
import Mathlib.Data.Fin.VecNotation
import Mathlib.Tactic.NormNum

/-!
A deterministic choice of access before the public signal. All money
is in units of the contribution from one completed and sold vehicle.
The checked receipt schedules, common conditional forecast, matched sets,
acceptance dates, second-price rule and linear margins are inputs.
-/
namespace Studies.MagnetOption
open ResearchLab.SlotOption ResearchLab.JointMove ResearchLab.DatedSupply ResearchLab.ExtraStock

abbrev Signal := Fin 4
abbrev Hidden := Fin 6
abbrev Table := Signal → Hidden → ℚ
abbrev World := Forecast Signal Hidden

/-- Rows: clear, profile, delay, stop. Columns within each pull:
timely, three months late, failed. No observation of a column at bidding. -/
def scheduleA : Signal → List ℕ := ![
  [2432,2431,2431,2408,2408,2408], [1719,1950,1506,2030,2408,2408],
  [0,0,0,2432,2431,2431], [0,0,0,0,0,0]]

def scheduleB : Signal → List ℕ := ![
  [600,600,600,600,600,600], [424,481,371,506,600,600],
  [0,0,0,600,600,600], [0,0,0,0,0,0]]

def calls (h : Hidden) : List ℕ :=
  if h.val < 3 then scheduleA 0 else [1673,1672,1672,2437,2436,2436]

def arrival (lead : ℕ) (h : Hidden) : ℕ :=
  lead + (h.val % 3) * 3

/-- Use opening stock at arrival. The tank holds every receipt even with
zero sales. The extra lot after the last order saves nothing. -/
def increment (flow demand : List ℕ) (t k : ℕ) : ℕ :=
  let days := List.zipWith Day.mk flow demand
  let cap := receipts days + k
  let opening := (days.take t).foldl (fun s d => carry cap d s) 0
  saved cap (days.drop t) opening k

def a (lead : ℕ) (s : Signal) (h : Hidden) :=
  increment (scheduleA s) (calls h) (arrival lead h) 1000

def b (s : Signal) (h : Hidden) :=
  increment (scheduleB s) (scheduleB 0) (arrival 1 h) 500

def standard : Table := fun s h => a 3 s h
def rush : Table := fun s h => a 1 s h
def expanded : Table := fun s h => b s h

/-- These are lower bounds, not bids. All other cells can stay unknown. -/
def floorN (s : Signal) (h : Hidden) : ℕ :=
  match s.val, h.val % 3 with
  | 1, 0 => 442
  | 2, 0 | 3, 0 | 3, 1 => 500
  | _, _ => 0

def lower : Table := fun s h => floorN s h

/-- After the first two aggregate queries only. -/
def partialN (s : Signal) (h : Hidden) : ℕ :=
  if (s.val = 2 ∧ h.val % 3 = 0) ∨ (s.val = 3 ∧ h.val % 3 = 1) then 500 else 0

def partialFloor : Table := fun s h => partialN s h

def weight (s : Signal) : Chance :=
  if s.val = 3 then ⟨1/3, by norm_num, by norm_num⟩
  else if s.val = 1 then ⟨1, by decide, by decide⟩ else ⟨0, by decide, by decide⟩

/-- April uses all 424 received against 600 calls. No knowledge
of the order of future receipts is needed for this particular floor. -/
theorem profile (ds : List Day) (demand : total ds = 3000) (supply : receipts ds = 2558) :
    442 ≤ saved 3482 ds 0 500 ∧ saved 3482 ds 0 500 ≤ 500 := by
  have h := bracket 3482 ds 0 500 0 (by omega) le_rfl
  rw [demand, supply] at h
  exact h

/- Check only the local schedules and the proposed lower bounds.
In particular this lemma has no dependency on B's dispatch. -/
set_option maxHeartbeats 2400000 in
theorem localBounds :
    (∀ s h, rush s h - lower s h ≤ 558) ∧
    (∀ s h, rush s h - mix (weight s) (standard s h) (partialFloor s h) ≤ 2000/3) := by
  have check : ∀ s h, a 1 s h ≤ 558 + floorN s h ∧
      3 * a 1 s h ≤ 2000 + if s.val = 3 then a 3 s h + 2 * partialN s h
        else if s.val = 1 then 3 * a 3 s h else 3 * partialN s h := by decide +kernel
  refine ⟨?_, ?_⟩
  · intro s h
    rw [sub_le_iff_le_add]
    unfold rush lower
    exact_mod_cast (check s h).1
  · intro s h
    have le := (check s h).2
    unfold rush standard partialFloor weight mix
    split_ifs at le ⊢ <;> have bound := (Nat.cast_le (α := ℚ)).mpr le <;>
      push_cast at bound <;> linarith

theorem schedules : ∀ s h, lower s h ≤ expanded s h ∧ expanded s h ≤ 500 := by
  have check : ∀ s h, floorN s h ≤ b s h ∧ b s h ≤ 500 := by decide +kernel
  intro s h
  unfold lower expanded
  exact_mod_cast check s h

/-- Even a looser price description yields a finite bound without
interchanging expectation and the option to pass. -/
theorem intermediate (w : World) (price : Table) (h : ∀ s i, partialFloor s i ≤ price s i) :
    (surplus w rush price - 350) - (surplus w standard price - 100) ≤ 1250/3 := by
  have r := substitute w standard rush price partialFloor weight (2000/3)
    (by norm_num) h localBounds.2
  linarith

inductive Access where
  | skip
  | regular
  | expedite
  deriving DecidableEq

def payoff (price : Table) : Access → World → ℚ
  | .skip, _ => 0
  | .regular, w => surplus w standard price - 100
  | .expedite, w => surplus w rush price - 350

theorem guard (price : Table) (sound : ∀ s h, lower s h ≤ price s h) :
    Guards (payoff price) .regular 308 := by
  intro other w
  cases other with
  | skip => dsimp [payoff]; linarith [can_pass w standard price]
  | regular => simp
  | expedite =>
    have r := substitute w standard rush price lower (fun _ => ⟨0, by decide, by decide⟩)
      558 (by decide) sound (by simpa [mix] using localBounds.1)
    dsimp only [payoff]
    linarith

/-- A strict minimax choice for every omitted continuation respecting
the four floors and the single-lot ceiling. -/
theorem unique (price : Table) (sound : ∀ s h, lower s h ≤ price s h)
    (cap : price 3 0 ≤ 500) (nonneg : 0 ≤ price 0 2) :
    ∀ choice, Minimax (payoff price) choice ↔ choice = .regular := by
  apply separated (guard price sound)
  intro choice ne
  cases choice with
  | regular => exact absurd rfl ne
  | skip =>
    refine ⟨.regular, certain 3 0, ?_⟩
    rw [payoff, payoff, at_atom, show standard 3 0 = 1000 by decide +kernel]
    linarith [le_max_right (0:ℚ) (1000 - price 3 0)]
  | expedite =>
    refine ⟨.skip, certain 0 2, ?_⟩
    rw [payoff, payoff, at_atom, show rush 0 2 = 0 by decide +kernel,
      max_eq_left (by linarith : 0 - price 0 2 ≤ 0)]
    norm_num

theorem reference : (∀ c, Minimax (payoff expanded) c ↔ c = .regular) ∧
    payoff expanded .expedite (certain 1 0) - payoff expanded .regular (certain 1 0) = 308 := by
  refine ⟨unique expanded (fun s h => (schedules s h).1)
    (schedules 3 0).2 (by decide +kernel), ?_⟩
  rw [payoff, payoff, at_atom, at_atom]
  decide +kernel

/-- The rival's gross values when profile or delay is on time and
when cutoff slips. The rival has one calendar per public signal. -/
def weakest (p : Table) := min (p 1 0) (min (p 2 0) (p 3 1))

structure Common (p : Table) : Prop where
  bounded : ∀ s h, 0 ≤ p s h ∧ p s h ≤ 500
  samePull : ∀ s, p s 0 = p s 3 ∧ p s 1 = p s 4
  sooner : p 3 1 ≤ p 3 0

set_option maxHeartbeats 3200000 in
theorem threshold (p : Table) (hp : Common p) (c : Access) :
    Minimax (payoff p) c ↔ (c = .regular ∧ 400 ≤ weakest p) ∨
      (c = .expedite ∧ weakest p ≤ 400) := by
  have bounded := hp.bounded
  have small : weakest p ≤ 500 :=
    (min_le_left _ _).trans (bounded 1 0).2
  have rel : ∀ s h, standard s h ≤ rush s h ∧
      (rush s h ≤ 500 ∨ (s = 1 ∧ h = 0) ∨ (s = 2 ∧ (h = 0 ∨ h = 3)) ∨
        (s = 3 ∧ (h = 0 ∨ h = 3 ∨ h = 1 ∨ h = 4))) := by
    have check : ∀ s h, a 3 s h ≤ a 1 s h ∧
        (a 1 s h ≤ 500 ∨ (s = 1 ∧ h = 0) ∨ (s = 2 ∧ (h = 0 ∨ h = 3)) ∨
          (s = 3 ∧ (h = 0 ∨ h = 3 ∨ h = 1 ∨ h = 4))) := by decide +kernel
    intro s h
    unfold standard rush
    exact_mod_cast check s h
  have big : ∀ s h, rush s h ≤ 1000 := by
    have check : ∀ s h, a 1 s h ≤ 1000 := by decide +kernel
    intro s h
    unfold rush
    exact_mod_cast check s h
  have sup : ∀ s h, rush s h - p s h ≤ 1000 - weakest p := by
    intro s h
    have r := big s h
    have x : weakest p ≤ p 1 0 := min_le_left _ _
    have y : weakest p ≤ p 2 0 := (min_le_right _ _).trans (min_le_left _ _)
    have z : weakest p ≤ p 3 1 := (min_le_right _ _).trans (min_le_right _ _)
    rcases (rel s h).2 with l | ⟨rfl,rfl⟩ | ⟨rfl,rfl|rfl⟩ | ⟨rfl,rfl|rfl|rfl|rfl⟩
    · linarith [(bounded s h).1]
    all_goals linarith [(hp.samePull 2).1, (hp.samePull 3).1, (hp.samePull 3).2, hp.sooner]
  have regular : Guards (payoff p) .regular (750 - weakest p) := by
    intro d w
    cases d with
    | skip => dsimp [payoff]; linarith [can_pass w standard p]
    | regular => linarith
    | expedite =>
      have g := substitute w standard rush p p (fun _ => ⟨0, by decide, by decide⟩)
        (1000 - weakest p) (by linarith) (fun _ _ => le_rfl) (by simpa [mix] using sup)
      dsimp [payoff]
      linarith
  have expedite : Guards (payoff p) .expedite 350 := by
    intro d w
    cases d with
    | skip => dsimp [payoff]; linarith [can_pass w rush p]
    | regular =>
      have g := substitute w rush standard p p (fun _ => ⟨1, by decide, by decide⟩)
        0 le_rfl (fun _ _ => le_rfl) (by simpa [mix] using fun s h => (rel s h).1)
      dsimp [payoff]
      linarith
    | expedite => simp
  have outside (v) (g : Guards (payoff p) .skip v) : 400 ≤ v := by
    have w := g .regular (certain 3 0)
    rw [payoff, payoff, at_atom, show standard 3 0 = 1000 by decide +kernel] at w
    linarith [(bounded 3 0).2, le_max_right (0:ℚ) (1000 - p 3 0)]
  have lost (v) (g : Guards (payoff p) .expedite v) : 350 ≤ v := by
    have w := g .skip (certain 0 2)
    rw [payoff, payoff, at_atom, show rush 0 2 = 0 by decide +kernel,
        max_eq_left (by linarith [(bounded 0 2).1] : 0 - p 0 2 ≤ 0)] at w
    linarith
  have hit : ∃ s h, p s h = weakest p ∧ rush s h = 1000 ∧ standard s h ≤ 378 := by
    unfold weakest
    by_cases x : p 1 0 ≤ min (p 2 0) (p 3 1)
    · rw [min_eq_left x]
      exact ⟨1,0,rfl,by decide +kernel⟩
    rw [min_eq_right (not_le.mp x).le]
    by_cases y : p 2 0 ≤ p 3 1
    · rw [min_eq_left y]
      exact ⟨2,0,rfl,by decide +kernel⟩
    rw [min_eq_right (not_le.mp y).le]
    exact ⟨3,1,rfl,by decide +kernel⟩
  have lowerBound (v) (g : Guards (payoff p) .regular v) :
      750 - max 378 (weakest p) ≤ v := by
    obtain ⟨s,h,e,a,b⟩ := hit
    have w := g .expedite (certain s h)
    rw [payoff, payoff, at_atom, at_atom, e, a] at w
    have u : max 0 (standard s h - weakest p) ≤ max 378 (weakest p) - weakest p :=
      max_le (sub_nonneg.mpr (le_max_right _ _))
        (sub_le_sub_right (b.trans (le_max_left _ _)) _)
    linarith [le_max_right (0:ℚ) (1000 - weakest p)]
  cases c with
  | skip =>
    simp only [reduceCtorEq, false_and, or_self, iff_false]
    exact fun h => by linarith [outside _ (h .expedite 350 expedite)]
  | regular =>
    simp only [reduceCtorEq, true_and, false_and, or_false]
    constructor
    · intro h
      have f := lowerBound _ (h .expedite 350 expedite)
      by_contra! bad
      linarith [max_lt (show (378:ℚ) < 400 by norm_num) bad]
    · intro ge d v g
      cases d with
      | regular => exact g
      | skip => exact fun i w => (regular i w).trans (by linarith [outside v g])
      | expedite => exact fun i w => (regular i w).trans (by linarith [lost v g])
  | expedite =>
    simp only [reduceCtorEq, true_and, false_and, false_or]
    constructor
    · intro h
      linarith [lost _ (h .regular _ regular)]
    · intro le d v g
      cases d with
      | expedite => exact g
      | skip => exact fun i w => (expedite i w).trans (by linarith [outside v g])
      | regular =>
        have m : max 378 (weakest p) ≤ 400 := max_le (by norm_num) le
        exact fun i w => (expedite i w).trans (by linarith [lowerBound v g])

theorem priced : Common expanded ∧ weakest expanded = 442 := by
  refine ⟨⟨?_, ?_, ?_⟩, ?_⟩
  · intro s h
    exact ⟨Nat.cast_nonneg _, (schedules s h).2⟩
  all_goals decide +kernel

def rows : List (String × List ℕ) :=
  let flatten (f : Signal → Hidden → ℕ) := (List.ofFn (fun s => List.ofFn (f s))).flatten
  [("a_in", (List.ofFn scheduleA).flatten), ("b_in", (List.ofFn scheduleB).flatten),
   ("calls", calls 0 ++ calls 3), ("terms", [1000,500,3,1,3,100,350]),
   ("standard", flatten (a 3)), ("rush", flatten (a 1)), ("expanded", flatten b),
   ("lower", flatten floorN), ("critical", [b 1 0, b 2 0, b 3 1])]

end Studies.MagnetOption
