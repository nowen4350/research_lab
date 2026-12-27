import ResearchLab.Information
import ResearchLab.Economics.Combinations
import ResearchLab.Economics.MaterialBalance
import ResearchLab.Information.ThresholdMenu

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

/-- Choose a units of design A before learning both qualified counts.
The remaining units are design B. Each lot is usable in full. -/
def delivers (a k j : Nat) : Prop :=
  a ≤ 1000000 ∧ copper a (1000000 - a) ≤ 6400000000 + 1000000 * k ∧
  steel a (1000000 - a) ≤ 10000000000 + 7000000 * j

/-- Fewest A units that can meet the copper bill given t lots. -/
def mixAt (t : Nat) : Nat := (390000719 - 1000000 * t) / 720

theorem mixAt_iff (t k j : Nat) (lo : 2 ≤ t) (hi : t ≤ 9) :
    delivers (mixAt t) k j ↔ t ≤ k ∧ 11 ≤ t + j := by
  unfold delivers mixAt copper steel
  omega

/-- No fixed mix is lost on the audit support by keeping only eight.
The dominating representative depends on a alone, never on k or j. -/
theorem reduce_mix (a : Nat) :
    ∃ t, 2 ≤ t ∧ t ≤ 9 ∧ ∀ k j, 2 ≤ k → 2 ≤ j →
      delivers a k j → delivers (mixAt t) k j := by
  let t := max 2 (min 9 ((390999999 - 720*a) / 1000000))
  have lo : 2 ≤ t := by unfold t; omega
  have hi : t ≤ 9 := by unfold t; omega
  refine ⟨t, lo, hi, ?_⟩
  intro k j hk hj ha
  rw [mixAt_iff t k j lo hi]
  unfold delivers copper steel at ha
  unfold t
  omega

/-- The clipped copper count alone preserves every possible delivery
on this support. The posterior and dependence structure play no role. -/
theorem one_report (k j : Nat) (hk : 2 ≤ k) (hj : 2 ≤ j) :
    delivers (mixAt (min k 9)) k j ↔ canComplete (1000000 * k) (7000000 * j) = true := by
  rw [mixAt_iff _ _ _ (by omega) (by omega), lot_boundary]
  omega

/-- The eight boundary states (k,11-k) require distinct actions.
No coarser signal can get all eight right, even if it sees both counts. -/
theorem distinguish (a k l : Nat) (hk : k ≤ 9) (hl : l ≤ 9)
    (x : delivers a k (11-k)) (y : delivers a l (11-l)) : k = l := by
  unfold delivers copper steel at x y
  omega

open ResearchLab.ThresholdMenu

/-- Zero means no available mix fits copper. Restricting to a menu
does not create a need to see steel before the choice. -/
theorem menu_rule (ts : List Nat) (valid : ∀ t ∈ ts, 2 ≤ t ∧ t ≤ 9) (k j : Nat) :
    (0 < pick k ts ∧ delivers (mixAt (pick k ts)) k j) ↔
      ∃ t ∈ ts, delivers (mixAt t) k j := by
  have bind (t) (h : t ∈ ts) := mixAt_iff t k j (valid t h).1 (valid t h).2
  constructor
  · rintro ⟨hp, h⟩
    exact ⟨_, (available k ts).2.resolve_left (by omega), h⟩
  · rintro ⟨t, ht, h⟩
    have ok := (bind t ht).mp h
    have lo := (valid t ht).1
    obtain ⟨hp, hs⟩ := (enough 11 k j ts).mpr ⟨t, ht, by omega, ok⟩
    have ⟨fit, mem⟩ := available k ts
    exact ⟨hp, (bind _ (mem.resolve_left (by omega))).mpr ⟨fit, hs⟩⟩

/-- Unnormalized posterior upper tails at the eight usable splits.
Check these inputs against the lot audit before using the score. -/
def tailMass : Nat → Nat
  | 2 => 20349
  | 3 => 20196
  | 4 => 19788
  | 5 => 19068
  | 6 => 18018
  | 7 => 16653
  | 8 => 15015
  | 9 => 13167
  | _ => 0

/-- Under independence, each ascending split adds a disjoint strip
of newly eligible steel counts. Repeating a split adds zero weight. -/
def stripMass : List Nat → Nat → Nat
  | [], _ => 0
  | t :: ts, covered =>
    let next := tailMass (11 - t)
    tailMass t * (next - covered) + stripMass ts next

/-- Exact finite search on the score, including ties and repeated splits. -/
theorem three_bound :
    ∀ x y z : Fin 8, x ≤ y → y ≤ z →
      stripMass [x.val + 2, y.val + 2, z.val + 2] 0 ≤ 393206814 := by
  decide +kernel

theorem first_four :
    stripMass [3, 5, 8] 0 = 393206814 ∧
    100 * 393206814 < 95 * 20349^2 ∧
    95 * 20349^2 ≤ 100 * stripMass [2, 4, 6, 8] 0 := by
  decide

/-- A plan reserves a of A and the remaining slots for B. To deliver q
after cancellations, intersect unrestricted feasibility with two caps.
Even if only one cap binds, the deliveries must still fit both bills. -/
theorem cancellable (a q c s : Nat) (ha : a ≤ 1000000) (hq : q ≤ 1000000) :
    (∃ x y, x + y = q ∧ x ≤ a ∧ y ≤ 1000000 - a ∧ copper x y ≤ c ∧ steel x y ≤ s) ↔
    (∃ x y, x + y = q ∧ copper x y ≤ c ∧ steel x y ≤ s) ∧
      6790 * q ≤ c + 720 * a ∧ 12480 * q ≤ s + 5250 * (1000000 - a) := by
  unfold copper steel
  constructor
  · rintro ⟨x, y, order, left, right, hc, hs⟩
    exact ⟨⟨x, y, order, hc, hs⟩, by omega⟩
  · rintro ⟨⟨x, y, order, hc, hs⟩, left, right⟩
    let z := min a (max x (q - (1000000 - a)))
    refine ⟨z, q - z, ?_⟩
    unfold z
    omega

end Studies.CoolingMix
/-! A signal restricts the choice of design. The loss here charges one for
any shortfall, regardless of its size. No distributional input is fixed. -/
namespace Studies.CoolingMix
open ResearchLab Classical

noncomputable def miss (s : ℕ × ℕ) (a : ℕ) : ℝ :=
  if delivers a s.1 s.2 then 0 else 1

/-- The copper-only policy minimizes weighted misses even against every
policy that can use both material counts. With normalized weights the risk
is the probability of an incomplete order. -/
theorem copper_optimal (states : Finset (ℕ × ℕ)) (weight : ℕ × ℕ → ℝ)
    (hw : ∀ s ∈ states, 0 ≤ weight s)
    (support : ∀ s ∈ states, 2 ≤ s.1 ∧ 2 ≤ s.2) (policy : ℕ × ℕ → ℕ) :
    risk states weight miss ((fun k => mixAt (min k 9)) ∘ Prod.fst) ≤
      risk states weight miss policy := by
  apply oracle_bound _ _ _ _ _ hw
  intro s hs
  obtain ⟨hk, hj⟩ := support s hs
  by_cases h : delivers (policy s) s.1 s.2
  · have ok := (one_report s.1 s.2 hk hj).mpr
      ((canComplete_iff _ _).mpr
        ⟨policy s, 1000000 - policy s, Nat.add_sub_of_le h.1, h.2⟩)
    simp only [miss, Function.comp_apply, if_pos ok, if_pos h, le_refl]
  · simp only [miss, if_neg h]
    split
    · exact zero_le_one
    · exact le_rfl

end Studies.CoolingMix

/-! A deterministic policy sees r = k or k+1, chosen after the two counts
are known. A row succeeds against either report only if both actions fit.
Actions 0 through 7 encode the eight splits 2 through 9. -/
namespace Studies.CoolingMix

def lotWeight (k : Nat) : Nat :=
  if k ≤ 8 then tailMass k - tailMass (k+1)
  else if k = 9 then 1980
  else if k = 10 then 2025
  else if k = 11 then 1980
  else tailMass (20-k) - tailMass (21-k)

def guarded (r : Nat) : Fin 8 := ⟨min 7 (r-3), by omega⟩

def guaranteed (k : Nat) (t u : Fin 8) : Nat :=
  if max t.val u.val + 2 ≤ k then
    lotWeight k * tailMass (9 - min t.val u.val)
  else 0

/-- Raising the action to k can at best gain the boundary cell (k,11-k).
It makes the previous copper row vulnerable to a report of k. -/
def credit (k : Nat) (t : Fin 8) : Nat :=
  if 3 ≤ k ∧ k ≤ t.val + 2 then lotWeight k * lotWeight (11-k) else 0

set_option maxHeartbeats 1600000 in
theorem step_bound :
    ∀ i : Fin 17, ∀ t u : Fin 8,
      guaranteed (i.val+2) t u + credit (i.val+3) u ≤
      guaranteed (i.val+2) (guarded (i.val+2)) (guarded (i.val+3)) + credit (i.val+2) t := by
  decide +kernel

def score (rule : Nat → Fin 8) : Nat → Nat
  | 0 => 0
  | i+1 => score rule i + guaranteed (i+2) (rule (i+2)) (rule (i+3))

theorem guarded_optimal (rule : Nat → Fin 8) :
    score rule 17 ≤ 395711658 ∧ score guarded 17 = 395711658 := by
  have prefixBound (n : Nat) (hn : n ≤ 17) :
      score rule n + credit (n+2) (rule (n+2)) ≤ score guarded n := by
    induction n with
    | zero => simp [score, credit]
    | succ i ih =>
      have step := step_bound ⟨i, by omega⟩ (rule (i+2)) (rule (i+3))
      change guaranteed (i+2) _ _ + credit (i+3) _ ≤
        guaranteed (i+2) (guarded (i+2)) (guarded (i+3)) + credit (i+2) _ at step
      have prev := ih (by omega)
      rw [score, score, show i + 1 + 2 = i + 3 by omega]
      omega
  have finalScore : score guarded 17 = 395711658 := by decide +kernel
  exact ⟨by have := prefixBound 17 (by decide); omega, finalScore⟩

end Studies.CoolingMix
