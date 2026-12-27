import ResearchLab.Economics.Vintage

namespace Studies.Vintage
open ResearchLab.Vintage

/-- Equal baseline service per machine. Newest first. The latest three years
sum the industry totals, earlier cohorts use thousands on the IFR charts. -/
def china : List ℕ :=
  [354226, 295045, 276288, 290000, 275000, 176000, 145000, 155000, 156000, 97000, 69000, 57000]

def usa : List ℕ :=
  [38428, 34168, 37587, 40000, 36000, 31000, 33000, 40000, 33000, 31000, 28000, 26000]

def point (v : List ℕ) (i : ℕ) := v[i]?.getD 0
def low (v : List ℕ) (i : ℕ) := point v i - if i < 3 then 0 else 500
def high (v : List ℕ) (i : ℕ) := point v i + if i < 3 then 0 else 500

def inside (v : List ℕ) (x : ℕ → ℕ) : Prop :=
  ∀ i < 12, low v i ≤ x i ∧ x i ≤ high v i

theorem bounds (v : List ℕ) (x : ℕ → ℕ) (hx : inside v x) (k : ℕ) (hk : k ≤ 12) :
    mass (low v) k ≤ mass x k ∧ mass x k ≤ mass (high v) k := by
  constructor
  · exact mass_le _ _ k fun i hi => (hx i (by omega)).1
  · exact mass_le _ _ k fun i hi => (hx i (by omega)).2

set_option maxRecDepth 4096 in
theorem age_order (c u : ℕ → ℕ) (hc : inside china c) (hu : inside usa u) : newer c u 12 := by
  apply envelope _ _ (low china) (high china) (low usa) (high usa)
  · exact fun k h => (bounds _ _ hc k h).1
  · exact (bounds _ _ hc 12 le_rfl).2
  · exact (bounds _ _ hu 12 le_rfl).1
  · exact fun k h => (bounds _ _ hu k h).2
  · have h : (List.range 12).all (fun k => decide
        (mass (high usa) k * mass (high china) 12 ≤ mass (low china) k * mass (low usa) 12))
        = true := by decide
    intro k hk
    exact of_decide_eq_true (List.all_eq_true.mp h k (List.mem_range.mpr hk))

/-- Per-machine gains are comparable within the two specified twelve-year
populations. Every weakly newer-favoring technological gain is allowed. -/
theorem all_gains (c u w : ℕ → ℕ) (hc : inside china c) (hu : inside usa u)
    (hw : declines w 12) :
    service u w 12 * mass c 12 ≤ service c w 12 * mass u 12 :=
  (profiles _ _ _).mp (age_order c u hc hu) w hw

theorem one_way (c u w : ℕ → ℕ) (hc : inside china c) (hu : inside usa u)
    (hw : declines w 12) (d : ℕ) (met : d * mass u 12 ≤ service u w 12) :
    d * mass c 12 ≤ service c w 12 := by
  have hu0 : 0 < mass (low usa) 12 := by decide
  exact covers (age_order c u hc hu) hw
    (Nat.lt_of_lt_of_le hu0 (bounds _ _ hu 12 le_rfl).1) met

/-- Services in thousandths per period. The post-change target is 106.5%
of baseline capacity. All new units get 1,200, up from 1,000. -/
def orders (x : ℕ → ℕ) (k : ℕ) : ℕ :=
  need (1065 * mass x 12)
    (1000 * (mass x 12 - x 0) + 200 * (mass x k - x 0)) 1200

theorem split_orders (c u : ℕ → ℕ) (hc : inside china c) (hu : inside usa u) :
    orders c 3 < c 0 ∧ u 0 < orders u 3 := by
  have c0 : c 0 = 354226 := by
    have h : 354226 ≤ c 0 ∧ c 0 ≤ 354226 := hc 0 (by decide)
    omega
  have u0 : u 0 = 38428 := by
    have h : 38428 ≤ u 0 ∧ u 0 ≤ 38428 := hu 0 (by decide)
    omega
  have c3 : 925559 ≤ mass c 3 := (bounds _ _ hc 3 (by decide)).1
  have u3 : mass u 3 ≤ 110183 := (bounds _ _ hu 3 (by decide)).2
  have cn : mass c 12 ≤ 2350059 := (bounds _ _ hc 12 le_rfl).2
  have un : 403683 ≤ mass u 12 := (bounds _ _ hu 12 le_rfl).1
  have cm : mass c 3 ≤ mass c 12 := by
    simp only [mass]
    omega
  unfold orders
  rw [c0, u0]
  constructor
  · apply Nat.lt_succ_of_le
    rw [sufficient _ _ _ _ (by decide)]
    omega
  · rw [← Nat.not_le, sufficient _ _ _ _ (by decide)]
    omega

def cases (v : List ℕ) := [1, 3, 12].map (orders (point v))

theorem three_rules :
    cases china = [422240, 327018, 90351] ∧ cases usa = [54134, 42175, 0] := by decide

/-- Same 200 extra ticks as before, now restricted to six older cohorts.
Current orders get the original 1,000 service ticks. -/
def retrofit (x : ℕ → ℕ) : ℕ :=
  need (1065 * mass x 12)
    (1000 * (mass x 12 - x 0) + 200 * (mass x 12 - mass x 6)) 1000

theorem reversed (c u : ℕ → ℕ) (hc : inside china c) (hu : inside usa u) :
    c 0 < retrofit c ∧ retrofit u < u 0 := by
  have c0 : 354226 ≤ c 0 ∧ c 0 ≤ 354226 := hc 0 (by decide)
  have u0 : 38428 ≤ u 0 ∧ u 0 ≤ 38428 := hu 0 (by decide)
  have c6 : 1665059 ≤ mass c 6 := (bounds _ _ hc 6 (by decide)).1
  have u6 : mass u 6 ≤ 218683 := (bounds _ _ hu 6 (by decide)).2
  have cn : mass c 12 ≤ 2350059 := (bounds _ _ hc 12 le_rfl).2
  have un : 403683 ≤ mass u 12 := (bounds _ _ hu 12 le_rfl).1
  have cm : mass c 6 ≤ mass c 12 := by
    simp only [mass]
    omega
  unfold retrofit
  constructor
  · rw [← Nat.not_le, sufficient _ _ _ _ (by decide)]
    omega
  · have h : need (1065 * mass u 12)
        (1000 * (mass u 12 - u 0) + 200 * (mass u 12 - mass u 6)) 1000 ≤ 38427 := by
      rw [sufficient _ _ _ _ (by decide)]
      omega
    omega

/-- Published stock, final flow, cohorts 1–3, cohorts 1–6. The latter
includes three rounded counts. -/
def cn : List ℕ := [2344856, 354226, 925559, 1666559]
def us : List ℕ := [408467, 38428, 110183, 217183]

def published : List ℕ → List ℕ
  | [s, n, t, h] =>
    ([n, t, s].map fun a => need (1065 * s) (1000 * (s - n) + 200 * (a - n)) 1200)
    ++ [need (1065 * s) (1000 * (s - n) + 100 * (s - t)) 1000,
        need (1065 * s) (1000 * (s - n) + 200 * (s - h)) 1000]
  | _ => []

theorem two_countries :
    published cn = [422202, 326980, 90430, 364712, 370983] ∧
    published us = [54149, 42190, 0, 35150, 26722] := by decide

/-- Each rounded pair is required to come from the same installation total.
The allowance on either side covers the two possible half-way roundings. -/
def partition (total domestic foreignGroup count : ℕ) : Prop :=
  count ≤ total ∧ domestic * 1000 ≤ count + 500 ∧ count ≤ domestic * 1000 + 500 ∧
  foreignGroup * 1000 ≤ total - count + 500 ∧ total - count ≤ foreignGroup * 1000 + 500

theorem band (a b d : ℕ) (ha : partition 276288 131 146 a)
    (hb : partition 295045 170 125 b) (hd : partition 354226 195 160 d) :
    300045 ≤ a+b ∧ a+b ≤ 301288 ∧ 494545 ≤ a+b+d ∧ a+b+d ≤ 496014 := by
  unfold partition at *
  omega

/-- Compare the increment at the original volume, assuming the US can
upgrade the latest three cohorts. Then ask if the original volume suffices
for the increased service target. -/
theorem eligibility (e : ℕ) :
    (200 * 110183 * 2344856 ≤ 200 * e * 408467 ↔ 632520 ≤ e) ∧
    (1065 * 2344856 ≤ 1000 * 2344856 + 200 * e ↔ 762079 ≤ e) := by omega

def all_new (past : ℕ) : ℕ :=
  need (1065 * 2344856) (1000 * (2344856 - 354226) + 200 * past) 1200

/-- All purchases are compatible. Only the domestic group can upgrade
among the two immediately preceding cohorts. -/
theorem sourcing (past : ℕ) (lo : 300045 ≤ past) (hi : past ≤ 301288) :
    632520 ≤ past + 354226 ∧ past + 354226 < 762079 ∧
    371987 ≤ all_new past ∧ all_new past ≤ 372194 := by
  unfold all_new
  refine ⟨by omega, by omega, ?_, ?_⟩
  · have h : ¬ need (1065 * 2344856) (1000 * (2344856 - 354226) + 200 * past) 1200
          ≤ 371986 := by
      rw [sufficient _ _ _ _ (by decide)]
      omega
    omega
  · rw [sufficient _ _ _ _ (by decide)]
    omega

def comparison : List (String × List ℕ) :=
  [("china", china), ("usa", usa), ("inputs", [1000, 1065, 1200, 500, 12, 1, 3, 12, 100, 6]),
    ("china_orders", cases china), ("usa_orders", cases usa),
    ("china_stock", cn), ("usa_stock", us), ("china_published", published cn),
    ("usa_published", published us), ("brands", [131,146,170,125,195,160]),
    ("access", [300045,301288,494545,496014,632520,762079,all_new 301288,all_new 300045])]

end Studies.Vintage
