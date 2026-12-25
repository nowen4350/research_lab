import Mathlib.Tactic.NormNum
import ResearchLab.Economics.FailureRate
import ResearchLab.Economics.Offset
import ResearchLab.Economics.OriginShares
import ResearchLab.Economics.Simultaneous
import ResearchLab.Economics.UnitValues

/-! Counts of tariff lines in the May–July 2025 comparison. NO and KG remain
separate. CheckReallocation compares the exact inputs against the Git records. -/
namespace Studies.Reallocation
open ResearchLab

/-- The two strict majorities survive every assignment of the missing
high-exposure product lines to decline, shortfall or persistence. -/
def majority (yes total missing : ℕ) : Prop :=
  ∀ extra votes : ℕ, extra ≤ missing → votes ≤ extra → total+extra < 2*(yes+votes)

theorem missed_half :
    majority 801 1077 13 ∧ majority 636 919 11 := by
  exact ⟨(Offset.robust _ _ _).mpr (by decide), (Offset.robust _ _ _).mpr (by decide)⟩

theorem persistent :
    majority 673 801 13 ∧ majority 485 636 11 := by
  exact ⟨(Offset.robust _ _ _).mpr (by decide), (Offset.robust _ _ _).mpr (by decide)⟩

/-- Keep the recorded decline screen fixed. Even the 80% common path
leaves a strict majority in each group, allowing for losses to matching. -/
theorem low_path :
    majority 603 1077 13 ∧ majority 470 919 11 := by
  exact ⟨(Offset.robust _ _ _).mpr (by decide), (Offset.robust _ _ _).mpr (by decide)⟩

/-- Using all highly exposed products as denominator changes the answer.
Here a hit must clear both the decline and shortfall screens. -/
theorem all_exposed (i j : ℕ) (hi : i ≤ 13) (hj : j ≤ 11) :
    2 * (801+i) < 2025 ∧ 2 * (636+j) < 1769 := by omega

/-- Among successful offsets the sum of past origin maxima would have
missed 133 and 125 even at an ideal allocation. Among lines where the
sum sufficed, fewer than half actually succeeded. -/
theorem enough_is_not_delivery :
    2 * (276 - 133 : ℕ) < 348 ∧ 2 * (283 - 125 : ℕ) < 363 ∧
    10 * 133 > 4 * (276 : ℕ) ∧ 10 * 125 > 4 * (283 : ℕ) := by decide

/-- Keep actual 2025 shipments. Cap each origin at its own higher
2023 or 2024 amount and forbid reallocation across origins. -/
theorem observed_growth :
    4 * (276 : ℕ) < 5 * 229 ∧ 4 * (283 : ℕ) < 5 * 242 := by decide

/-- An additional loss of a quarter of outside receipts leaves fewer
than half of prior recoveries intact for NO and more than half for KG.
Losing only a tenth leaves a majority intact in both. -/
theorem additional_loss :
    2 * (111 : ℕ) < 276 ∧ 283 < 2 * (153 : ℕ) ∧
    276 < 2 * (198 : ℕ) ∧ 283 < 2 * (225 : ℕ) := by decide

/-- NO and KG have different order units and a different count of products.
Doubling the reference order and excluding Chinese supply leaves fewer
than one in twenty adequately covered in each case, at realized outside volumes. -/
theorem twice :
    20 * (49 : ℕ) < 2012 ∧ 20 * (69 : ℕ) < 1758 := by decide

/-- Average nominal values per origin held fixed on current quantities.
At twice the base-volume cap, fewer than half of the signs reproduced
with unrestricted quantities still reverse in each group. -/
theorem value_ceiling :
    2 * (51 : ℕ) < 132 ∧ 2 * (15 : ℕ) < 45 ∧
    2 * (132 : ℕ) > 190 ∧ 2 * (45 : ℕ) < 106 := by decide

/-- Capped retention errors in millionths of a percentage point.
The extra peak detail misses a one-point gain against the pooled rule
for NO. It also loses narrowly to an unchanged order for KG. -/
theorem peaks_fail :
    20011529 < (19462889 + 1000000 : ℕ) ∧ 20777224 < (20780450 : ℕ) := by decide

/-- The same half-offset conclusions survive two vintages of the cooling
series. A positive offset need not cover half the loss. All units are items. -/
def met (c t d u : ℤ) : Prop := 0 < c - d ∧ 2 * (u - d - (t - c)) ≥ c - d

theorem two_sources :
    ¬ met 1108245 2468610 583240 2164261 ∧ ¬ met 1100215 2454714 583189 2162493 ∧
    met 1457104 6451254 877314 6435822 ∧ met 1468261 6455722 879555 6438071 := by
  unfold met
  decide

/-- A past peak cannot cover the threshold. Some new country-level volume
is then necessary for a later recovery, allowing the target to be odd in
physical units. A previously existing origin can supply the increment. -/
theorem new_flow {I : Type*} (s : Finset I) (a b z : I → ℤ) (loss : ℤ)
    (covered : 2 * Simultaneous.amount s b + loss ≤ 2 * Simultaneous.amount s z)
    (tight : 2 * Simultaneous.separate s a b < 2 * Simultaneous.amount s b + loss) :
    ∃ i ∈ s, a i < z i ∧ b i < z i := by
  apply Simultaneous.need_new s a b z (Simultaneous.amount s z) le_rfl
  omega

/-- Application to continuing origins. Entrants supply nonnegative quantities
and old origins that fall to zero have a negative change. If existing origins
alone could raise value on fewer units, a higher-base-value origin expands
while a lower-base-value one contracts. -/
theorem composition {I : Type*} (s : Finset I) (d p : I → ℚ) (new : ℚ)
    (hp : ∀ i ∈ s, 0 ≤ p i) (entry : 0 ≤ new)
    (fall : (∑ i ∈ s, d i) + new < 0)
    (rise : 0 < ∑ i ∈ s, p i * d i) :
    ∃ i ∈ s, ∃ j ∈ s, 0 < d i ∧ d j < 0 ∧ p j < p i :=
  UnitValues.switch s d p hp (by linarith) rise

/-- Count a product in the concentrated group only with positive
outside volume. At least one recorded origin then accounts for half
the outside volume or more. The name of a firm cannot be inferred. -/
theorem outside_half {I : Type*} (s : Finset I) (x : I → ℤ)
    (hu : ∀ i ∈ s, 0 ≤ x i)
    (h : OriginShares.concentrated s x) :
    ∃ i ∈ s, (∑ j ∈ s, x j) ≤ 2 * x i :=
  OriginShares.half s x h hu

/-- Fixed coverage comparison. Holding the size-matched products fixed,
the added weighting step moves the result by less than a percentage point
in both units. Removing unmatched products changes the heading/share result
by over three points. These differences are descriptive. -/
theorem change_of_sample :
    3 / (100 : ℚ) < 175547 / 3363360 - 457 / 38220 ∧
    3 / (100 : ℚ) < 421 / 13930 - (-2) / 315 ∧
    0 < 32 / (2580 : ℚ) - 457 / 38220 ∧
    32 / (2580 : ℚ) - 457 / 38220 < 1 / 100 ∧
    0 < 0 / (105 : ℚ) - (-2) / 315 ∧
    0 / (105 : ℚ) - (-2) / 315 < 1 / 100 := by norm_num

/-- A selected product may have no matching outcome. Retain those products
in both adverse assignments. All fields count lines, never dollars. -/
structure Counts where
  high : ℕ
  missing : ℕ
  large : ℕ
  joint : ℕ

def items : Counts := ⟨2012, 13, 1077, 801⟩
def mass : Counts := ⟨1758, 11, 919, 636⟩

/-- Target years 2015 to 2024 in ascending order, with a fresh screen each year. -/
def earlierItems : List Counts :=
  [ ⟨1738, 6, 373, 298⟩,
    ⟨1736, 11, 446, 373⟩,
    ⟨1652, 108, 356, 267⟩,
    ⟨1649, 5, 336, 268⟩,
    ⟨1813, 5, 650, 513⟩,
    ⟨1671, 10, 663, 576⟩,
    ⟨1887, 21, 400, 251⟩,
    ⟨1889, 116, 486, 359⟩,
    ⟨1948, 9, 904, 783⟩,
    ⟨1961, 6, 443, 349⟩ ]

def earlierMass : List Counts :=
  [ ⟨1776, 10, 546, 396⟩,
    ⟨1788, 12, 629, 471⟩,
    ⟨1696, 91, 448, 311⟩,
    ⟨1726, 19, 489, 346⟩,
    ⟨1860, 16, 866, 623⟩,
    ⟨1589, 22, 675, 550⟩,
    ⟨1694, 15, 561, 328⟩,
    ⟨1584, 81, 505, 355⟩,
    ⟨1594, 7, 767, 637⟩,
    ⟨1699, 21, 452, 307⟩ ]

def selected (r : Counts) : ℕ := r.high + r.missing

def ahead (f : Counts → ℕ) (a b : Counts) : Bool :=
  decide ((f b + b.missing) * selected a < f a * selected b)

/-- Compare two full-screen rates by cross-multiplication, assigning either
event status to each unmatched product independently. -/
theorem adverse (f : Counts → ℕ) (a b : Counts) :
    ahead f a b = true ↔
      ∀ i j : ℕ, i ≤ a.missing → j ≤ b.missing →
        (f b + j) * selected a < (f a + i) * selected b := by
  rw [FailureRate.rank]
  exact decide_eq_true_iff

theorem widest :
    earlierItems.all (ahead Counts.large items) = true ∧
    earlierMass.all (ahead Counts.large mass) = true := by decide

theorem adverseJoint :
    (earlierItems.filter (ahead Counts.joint items)).length = 9 ∧
    (earlierMass.filter (ahead Counts.joint mass)).length = 9 := by decide

/-- The only higher observed joint share was in 2023. The order between
2023 and 2025 can reverse for items but survives for kilograms. -/
theorem earlier_joint :
    801 * (1948 : ℕ) < 783 * 2012 ∧ 636 * (1594 : ℕ) < 637 * 1758 ∧
    783 * (2012 + 13 : ℕ) < (801 + 13) * (1948 + 9) ∧
    (636 + 11) * (1594 + 7 : ℕ) < 637 * (1758 + 11) := by decide

/-- Direction reverses when the denominator changes to large declines.
Only two earlier conditional rates are lower in each unit. -/
theorem conditional_rank :
    (earlierItems.filter (fun x => decide (x.joint * items.large <
      items.joint * x.large))).length = 2 ∧
    (earlierMass.filter (fun x => decide (x.joint * mass.large <
      mass.joint * x.large))).length = 2 := by decide

end Studies.Reallocation
