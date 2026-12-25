import Mathlib.Data.Nat.Basic

/-! Allocation with two sources. Counts share a population, specification, place,
    deadline and unit. Reinterpret a count as grams or as probability ticks. -/

namespace ResearchLab.Exposure

/-- Of a demand d, x units can be attributed to the first pool when
    the other pool covers the rest. Unused units may be left over. -/
def Fits (a b d x : ℕ) : Prop := x ≤ a ∧ ∃ y ≤ b, x + y = d

variable (a b d x : ℕ)

theorem interval : Fits a b d x ↔ d - b ≤ x ∧ x ≤ min d a := by
  constructor
  · rintro ⟨_, y, _, _⟩
    omega
  · intro h
    exact ⟨by omega, d - x, by omega, by omega⟩

theorem possible : (∃ x, Fits a b d x) ↔ d ≤ a + b := by
  constructor
  · rintro ⟨x, _, y, _, _⟩
    omega
  · intro h
    exact ⟨d - b, (interval ..).mpr (by omega)⟩

theorem endpoints (h : d ≤ a + b) :
    Fits a b d (d-b) ∧ Fits a b d (min d a) := by
  rw [interval, interval]
  omega

/-- No prior distribution over allocations. Require a feasible comparison. -/
theorem necessary (h : d ≤ a+b) :
    (∀ x, Fits a b d x → 0 < x) ↔ b < d := by
  constructor
  · intro all
    have := all _ (endpoints a b d h).1
    omega
  · intro hb z hz
    rw [interval] at hz
    omega

/-- For two sets of sizes a and d in a common population n, the intersection x
    is feasible exactly when the four cells can be filled. -/
def Table (n a d x : ℕ) : Prop :=
  ∃ ab ac rest : ℕ, x+ab=a ∧ x+ac=d ∧ x+ab+ac+rest=n

theorem joint (n : ℕ) (ha : a ≤ n) : Table n a d x ↔ Fits a (n-a) d x := by
  rw [interval]
  constructor
  · rintro ⟨ab, ac, rest, _, _, _⟩
    omega
  · intro h
    exact ⟨a-x,d-x,n-a-(d-x), by omega, by omega, by omega⟩

/-- Unit count after losing the first pool. b is *available* by the
    deadline. When b is only a ceiling, this is an optimistic loss. -/
theorem shortfall (h : d ≤ a+b) :
    min d (a+b) - min d b = d-b ∧ Fits a b d (d-b) := by
  exact ⟨by omega, (endpoints a b d h).1⟩

/-- Bound on a single undisclosed item. A displayed top-k row caps each
    omitted amount. The residual mass is a separate joint constraint. -/
theorem omitted (cut tailMass q rest : ℕ) (rank : q ≤ cut)
    (balance : q + rest = tailMass) : q ≤ min cut tailMass := by omega

/-- If up to n other omitted lines can absorb mass, the lower end can
    be strictly positive. The remaining bin is an aggregate capacity. -/
theorem omitted_range (cut tailMass n q : ℕ) :
    (q ≤ cut ∧ ∃ rest ≤ n*cut, q + rest = tailMass) ↔
      tailMass - n*cut ≤ q ∧ q ≤ min tailMass cut := by
  exact interval cut (n*cut) tailMass q

/-- Cross-multiplied fraction bounds, valid for reporting percentages
    when the displayed sums are positive. No independence assumption. -/
theorem share (l u s t c o : ℕ) (hl : l ≤ c) (hu : c ≤ u)
    (hs : s ≤ o) (ht : o ≤ t) :
    l * (c+o) ≤ c * (l+t) ∧ c * (u+s) ≤ u * (c+o) := by
  simp only [Nat.mul_add]
  rw [Nat.mul_comm l c, Nat.mul_comm c u]
  exact ⟨Nat.add_le_add_left (Nat.mul_le_mul hl ht) _,
    Nat.add_le_add_left (Nat.mul_le_mul hu hs) _⟩

/-- A positive share of imports strictly overstates the share of
    imports plus local production precisely when the local flow is positive.
    Cross multiply over the same import numerator m. -/
theorem dilute (m imports localMass : ℕ) :
    (m * imports < m * (imports + localMass)) ↔ 0 < m ∧ 0 < localMass := by
  rw [Nat.mul_add]
  constructor
  · intro h
    by_cases hm : m = 0
    · simp [hm] at h
    by_cases hl : localMass = 0
    · simp [hl] at h
    omega
  · rintro ⟨hm, hl⟩
    have := Nat.mul_pos hm hl
    omega

/-- Two possible channels in the same population, with unknown overlap.
    Size u of their union counts each exposed unit at most once. -/
def UnionSize (n first second u : ℕ) : Prop :=
  ∃ overlap, Table n first second overlap ∧ u + overlap = first + second

theorem union_range (n u : ℕ) (ha : a ≤ n) :
    UnionSize n a b u ↔ max a b ≤ u ∧ u ≤ min n (a+b) := by
  simp only [UnionSize, joint _ _ _ _ ha, interval]
  constructor
  · rintro ⟨x,⟨_,_⟩,_⟩
    omega
  · intro h
    exact ⟨a+b-u, by omega⟩

/-- A buyer must use at least one channel in *every* admissible overlap
    and allocation exactly when even complete nesting leaves too few alternatives. -/
theorem unavoidable (n : ℕ) (ha : a ≤ n) (hb : b ≤ n) (hd : d ≤ n) :
    (∀ u, UnionSize n a b u → ∀ z, Fits u (n-u) d z → 0 < z) ↔
    n - max a b < d := by
  constructor
  · intro h
    exact (necessary (max a b) (n-max a b) d (by omega)).mp
      (h _ ((union_range a b n (max a b) ha).mpr (by omega)))
  · intro h u hu
    rw [union_range _ _ _ _ ha] at hu
    exact (necessary u (n-u) d (by omega)).mpr (by omega)

/-- A directly observed count and a disjoint second route of unknown
    attribution. This is a bound on channels inside the given pool only. -/
theorem route_bounds (n t : ℕ) (p : a+b ≤ n) (unknown : t ≤ b) :
    n - (a+b) ≤ n - (a+t) ∧ n - (a+t) ≤ n-a ∧ a+t ≤ n := by omega

/-- The component total m includes verified amounts a from the first
    pool and b from the second. At most r and s more can come from the
    respective unresolved bulk masses. No information on chemical origin. -/
def Component (m a b r s x : ℕ) : Prop :=
  ∃ i j, i ≤ r ∧ j ≤ s ∧ a+i=x ∧ x+b+j=m

theorem component_range (m r s : ℕ) (h : a+b ≤ m) :
    Component m a b r s x ↔
      a + (m-(a+b)-s) ≤ x ∧ x ≤ a + min (m-(a+b)) r := by
  have z : Component m a b r s x ↔
      a ≤ x ∧ Fits r s (m-(a+b)) (x-a) := by
    constructor
    · rintro ⟨i,j,_,_,_,_⟩
      exact ⟨by omega,by omega,j,by omega⟩
    · rintro ⟨_,_,j,_,_⟩
      exact ⟨x-a,j,by omega⟩
  rw [z,interval]
  omega

end ResearchLab.Exposure
