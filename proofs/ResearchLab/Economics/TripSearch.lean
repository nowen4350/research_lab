import ResearchLab.Economics.TripSpec

/-!
For fixed capacities and prices, proof search reduces to finding an exchange.
A lower bound on the number of X trips accounts for both caps. An exchange
limits the number of X counts to inspect above this bound, even if the pool
of Y trips is scarce. All arithmetic on capacity, price and demand is exact.
-/
namespace ResearchLab.Trips

def ceilDiv (n d : Nat) : Nat := (n + d - 1) / d

theorem ceil_le {n d k : Nat} (hd : 0 < d) : ceilDiv n d ≤ k ↔ n ≤ d * k := by
  rw [← Nat.lt_succ_iff, ceilDiv, Nat.div_lt_iff_lt_mul hd, Nat.succ_mul, Nat.mul_comm k d]
  omega

variable (m : Menu) (o : Order)

/-- How many Y trips are needed once X is fixed? -/
def fill (x : Nat) : Nat := ceilDiv (o.demand - m.a * x) m.b

def plan (x : Nat) : Plan := (x, fill m o x)

theorem fill_le (x y : Nat) : fill m o x ≤ y ↔ o.demand ≤ m.a * x + m.b * y := by
  unfold fill
  rw [ceil_le m.b_pos]
  omega

theorem supplies (x : Nat) : o.demand ≤ m.a * x + m.b * fill m o x :=
  (fill_le m o x _).mp (Nat.le_refl _)

/-- The Y cap can force some X trips. If X is larger than Y, the combined
trip cap can independently force more X trips. -/
def lower : Nat :=
  max (ceilDiv (o.demand - m.b * o.yCap) m.a)
    (if m.b < m.a then ceilDiv (o.demand - m.b * o.trips) (m.a - m.b) else 0)

theorem lower_le {x y : Nat} (h : feasible m o (x, y)) : lower m o ≤ x := by
  change x ≤ _ ∧ y ≤ _ ∧ x + y ≤ _ ∧ o.demand ≤ m.a * x + m.b * y at h
  have cap := Nat.mul_le_mul_left m.b h.2.1
  have pool := Nat.mul_le_mul_left m.b h.2.2.1
  rw [Nat.mul_add] at pool
  unfold lower
  apply Nat.max_le_of_le_of_le
  · rw [ceil_le m.a_pos]
    omega
  · split
    · rw [ceil_le (by omega), Nat.sub_mul]
      omega
    · omega

/-- Move left from any feasible count. Refill with just enough Y. This
remains feasible until the lower bound, including when X is smaller. -/
theorem down {x y t : Nat} (h : feasible m o (x, y))
    (lo : lower m o ≤ t) (hi : t ≤ x) : feasible m o (plan m o t) := by
  change x ≤ _ ∧ y ≤ _ ∧ x + y ≤ _ ∧ o.demand ≤ m.a * x + m.b * y at h
  have ht : t ≤ o.trips := by omega
  unfold lower at lo
  have hy := (ceil_le m.a_pos).mp (Nat.le_trans (Nat.le_max_left _ _) lo)
  have add : m.b * (o.trips - t) + m.b * t = m.b * o.trips := by
    rw [← Nat.mul_add, Nat.sub_add_cancel ht]
  refine ⟨Nat.le_trans hi h.1, (fill_le m o t _).mpr (by omega), ?_, supplies m o t⟩
  suffices fill m o t ≤ o.trips - t by
    change t + fill m o t ≤ o.trips
    omega
  rw [fill_le]
  by_cases hb : m.b < m.a
  · rw [if_pos hb] at lo
    have step := (ceil_le (Nat.sub_pos_of_lt hb)).mp (Nat.le_trans (Nat.le_max_right _ _) lo)
    rw [Nat.sub_mul] at step
    have := Nat.mul_le_mul_right t (Nat.le_of_lt hb)
    omega
  · have pool := Nat.mul_le_mul_left m.b h.2.2.1
    rw [Nat.mul_add] at pool
    have gap := Nat.mul_le_mul_right (x-t) (Nat.le_of_not_lt hb)
    rw [Nat.mul_sub, Nat.mul_sub] at gap
    have hbtx := Nat.mul_le_mul_left m.b hi
    have := Nat.mul_le_mul_left m.a hi
    omega

/-- An exchange replaces p trips of X with q trips of Y. The resulting
payload can be larger, but the price must be no higher. -/
def swap (p q : Nat) : Prop :=
  0 < p ∧ m.a * p ≤ m.b * q ∧ m.v * q ≤ m.u * p

def width (p : Nat) : Prop := ∃ q, swap m p q

theorem default_width : width m m.b := by
  refine ⟨m.a, m.b_pos, by rw [Nat.mul_comm]; exact Nat.le_refl _, ?_⟩
  rw [Nat.mul_comm m.v m.a, Nat.mul_comm m.u m.b]
  exact m.ordered

/-- Even if making the literal exchange would violate a cap, refilling
afterwards clips the Y count to the minimum, and that is feasible by down. -/
theorem exchange {p x y : Nat} (hw : width m p)
    (hp : p ≤ x) (h : feasible m o (x, y)) :
    bill m (plan m o (x - p)) ≤ bill m (x, y) := by
  obtain ⟨q, _, size, price⟩ := hw
  have demand : o.demand ≤ m.a * x + m.b * y := h.2.2.2
  have ar : m.a * (x-p) + m.a * p = m.a * x := by rw [← Nat.mul_add, Nat.sub_add_cancel hp]
  have ca : m.u * (x-p) + m.u * p = m.u * x := by rw [← Nat.mul_add, Nat.sub_add_cancel hp]
  have enough : fill m o (x-p) ≤ y + q := by
    rw [fill_le, Nat.mul_add]
    omega
  have cost := Nat.mul_le_mul_left m.v enough
  rw [Nat.mul_add] at cost
  change m.u * (x-p) + m.v * fill m o (x-p) ≤ m.u * x + m.v * y
  omega

/-- Every feasible solution has an equally good or cheaper counterpart
among the first p consecutive X counts starting at lower. -/
def covers (p : Nat) : Prop :=
  ∀ z, feasible m o z → ∃ t, lower m o ≤ t ∧ t < lower m o + p ∧
    feasible m o (plan m o t) ∧ bill m (plan m o t) ≤ bill m z

theorem window {p : Nat} (hw : width m p) : covers m o p := by
  rintro ⟨x, y⟩ h
  have pp : 0 < p := by obtain ⟨q, hh⟩ := hw; exact hh.1
  induction x using Nat.strongRecOn generalizing y with
  | ind x ih =>
    have xl := lower_le m o h
    by_cases near : x < lower m o + p
    · refine ⟨x, xl, near, down m o h xl (Nat.le_refl _), ?_⟩
      exact Nat.add_le_add_left (Nat.mul_le_mul_left m.v ((fill_le m o x y).mpr h.2.2.2)) _
    · have hf := down m o h (t := x-p) (by omega) (by omega)
      obtain ⟨t, tl, th, tf, tb⟩ := ih (x-p) (by omega) (fill m o (x-p)) hf
      exact ⟨t, tl, th, tf, Nat.le_trans tb (exchange m o hw (by omega) h)⟩


/-- A family that forces the exchange. Start with w X trips and no Y trips.
Set the caps so that an all-Y plan is feasible as well. -/
def testOrder (w : Nat) : Order :=
  let y := ceilDiv (m.a * w) m.b
  ⟨m.a * w, w + y, w, y⟩

theorem test_zero (w : Nat) : lower m (testOrder m w) = 0 := by
  let y := ceilDiv (m.a * w) m.b
  have cap : m.a * w ≤ m.b * y := (ceil_le m.b_pos).mp (Nat.le_refl _)
  have ok : feasible m (testOrder m w) (0, y) := by
    simp [feasible, testOrder, y]
    exact cap
  exact Nat.eq_zero_of_le_zero (lower_le m _ ok)

/-- A prefix of length w suffices uniformly over all orders if and only if
at most w X trips admit a non-worsening exchange. This is sharp for this
particular restriction of the search, not a lower bound on every algorithm. -/
theorem sharp (w : Nat) :
    (∀ r, covers m r w) ↔ ∃ p, p ≤ w ∧ width m p := by
  constructor
  · intro all
    have ok : feasible m (testOrder m w) (w, 0) := by simp [feasible, testOrder]
    obtain ⟨t, _, ht, hf, hc⟩ := all (testOrder m w) (w,0) ok
    rw [test_zero, Nat.zero_add] at ht
    refine ⟨w - t, Nat.sub_le _ _, fill m (testOrder m w) t, Nat.sub_pos_of_lt ht, ?_, ?_⟩
    · have supply : m.a * w ≤ m.a * t + m.b * fill m (testOrder m w) t := hf.2.2.2
      rw [Nat.mul_sub]
      omega
    · change m.u * t + m.v * fill m (testOrder m w) t ≤ m.u * w + m.v * 0 at hc
      rw [Nat.mul_zero] at hc
      rw [Nat.mul_sub]
      omega
  · rintro ⟨p, hp, hw⟩ r z hz
    obtain ⟨x, h1, h2, hf, hc⟩ := window m r hw z hz
    exact ⟨x, h1, by omega, hf, hc⟩

end ResearchLab.Trips
