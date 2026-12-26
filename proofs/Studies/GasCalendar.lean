import ResearchLab.Economics.DatedSupply

/-! Finland, June through August. Quantities are kWh unless stated.
The conditional game compares the same stakes and orders under two
fallback schedules. It does not assign any party a utility or a motive. -/
namespace Studies.GasCalendar

open ResearchLab.DatedSupply ResearchLab.Refusal ResearchLab.Relief

def paired : List Day → ℕ
  | [] => 0
  | d :: ds => min d.order d.incoming + paired ds

theorem same_date (ds : List Day) :
    paired ds + miss 0 ds 0 = total ds := by
  induction ds with
  | nil => rfl
  | cons d ds ih =>
    simp only [paired, total, miss, carry, Nat.zero_min]
    omega

/-- A contract makes only the timely service deliverable. -/
def pressure (m : Terms) (ds : List Day) (cap s : ℕ) :=
  starts (contest m (total ds - miss cap ds s))

theorem threshold (m : Terms) (ds : List Day) (cap s t : ℕ)
    (hs : s ≤ cap) (hd : m.demand = total ds)
    (hc : 0 < m.cost) (hp : m.entry < m.prize)
    (hk : ∀ z, 0 < m.keep z) (ht : ∀ z, m.keep z ≤ m.entry ↔ z ≤ t) :
    pressure m ds cap s = false ↔ miss cap ds s ≤ min (absorb m) t := by
  unfold pressure
  rw [deterrence m ds cap s t hs hd hc hp (hk _) (ht _)]
  exact ⟨fun ⟨_,h,k⟩ => Nat.le_trans (optimal h) k, fun k => ⟨_,attained cap ds s hs,k⟩⟩

/-- A change in the calendar deters the attempt exactly on a half-open
interval. The original calendar can have greater aggregate capacity. -/
theorem switch (m : Terms) (p q : List Day) (cap s t : ℕ)
    (hs : s ≤ cap) (h₁ : m.demand = total p) (h₂ : m.demand = total q)
    (hc : 0 < m.cost) (hp : m.entry < m.prize)
    (hk : ∀ z, 0 < m.keep z) (ht : ∀ z, m.keep z ≤ m.entry ↔ z ≤ t) :
    (pressure m p cap s = true ∧ pressure m q cap s = false) ↔
      miss cap q s ≤ min (absorb m) t ∧ min (absorb m) t < miss cap p s := by
  have a := threshold m p cap s t hs h₁ hc hp hk ht
  have b := threshold m q cap s t hs h₂ hc hp hk ht
  have yes (x : Bool) : x = true ↔ ¬ x = false := by cases x <;> decide
  rw [yes, a, b]
  omega

def published := 19*65400000 + 11*45600000 + 31*12000000 + 31*65400000
def contingency := 92*40560000
def july := 735900000
def gap := july - 31*12000000

theorem calendars :
    published = 4143600000 ∧ contingency = 3731520000 ∧
    2253500000 < contingency ∧ contingency < published ∧
    31500000 < 40560000 ∧ 40560000 < 65000000 ∧
    12000000 < 19200000 ∧ gap = 363900000 ∧
    gap ≤ 30 * (45600000 - 31500000) := by decide

/-- Only the range of tolerances is identified under this game.
The implication relies on the two shortfalls as checked inputs. -/
theorem application (m : Terms) (p q : List Day) (t : ℕ)
    (h₁ : m.demand = total p) (h₂ : m.demand = total q)
    (a : miss 0 p 0 = gap) (b : miss 0 q 0 = 0)
    (hc : 0 < m.cost) (hp : m.entry < m.prize)
    (hk : ∀ z, 0 < m.keep z) (ht : ∀ z, m.keep z ≤ m.entry ↔ z ≤ t) :
    (pressure m p 0 0 = true ∧ pressure m q 0 0 = false) ↔
      min (absorb m) t < 363900000 := by
  rw [switch m p q 0 0 t (by decide) h₁ h₂ hc hp hk ht, a, b]
  exact and_iff_right (Nat.zero_le _)

theorem earlier_decline :
    2*4906200000 < 10518800000 ∧
    52*2607700000 < 100*1367000000 ∧ 100*1367000000 < 53*2607700000 ∧
    52*4260900000 < 100*2253500000 ∧ 100*2253500000 < 53*4260900000 := by decide

/-- Shortfall under the one-source accounting exercise, with kWh on both sides. -/
theorem july_entry :
    12000000 < 19252701 ∧ 12000000 < 19414310 ∧
    727541351 < 910214682 ∧ 727541351 - 378830683 = 348710668 ∧
    727541351 - 202528913 = 525012438 ∧ 202528913 < 327371761 := by decide

end Studies.GasCalendar
