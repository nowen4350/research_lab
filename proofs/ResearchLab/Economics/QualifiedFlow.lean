import ResearchLab.Economics.DatedSupply

/-! One good, two receipts rates. `order` slots expire per day. Receipts rise
after a qualification delay. All quantities are nonnegative integer multiples
of a common unit. Early inventory carries, missed production cannot catch up. -/

namespace ResearchLab.QualifiedFlow

open ResearchLab.DatedSupply

/-- With room for the required buffer, a unit short at opening costs exactly
one completion until the opening requirement is met. -/
theorem deficit (days : List Day) (cap stock : ℕ) (room : size days ≤ cap) :
    miss cap days stock = opening days - stock := by
  induction days generalizing stock with
  | nil => simp [miss, opening]
  | cons d rest ih =>
    have h := peak rest
    rw [size] at room
    rw [miss, opening, ih _ (by omega)]
    unfold carry
    omega

/-- The entire order is always a sufficient storage limit. -/
theorem enough_room (days : List Day) : size days ≤ total days := by
  induction days with
  | nil => simp [size, total]
  | cons d rest ih =>
    have h := peak rest
    rw [size, total, opening]
    omega

/-- A block with a constant rate can be compressed before any continuation. -/
theorem block (n : ℕ) (d : Day) (rest : List Day) :
    opening (List.replicate n d ++ rest) =
      n * d.order + opening rest - n * d.incoming := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [List.replicate_succ, List.cons_append, opening, ih, Nat.succ_mul, Nat.succ_mul]
    by_cases h : d.incoming ≤ d.order
    · have := Nat.mul_le_mul_left n h
      omega
    · omega

def phases (early late order base extra : ℕ) :=
  List.replicate early (Day.mk base order) ++
  List.replicate late (Day.mk (base + extra) order)

/-- The worst cumulative shortfall occurs at opening, the first possible
switch to qualified material, or the end. Nat subtraction floors at zero. -/
def loss (early late order base extra stock : ℕ) :=
  max (early * order - (stock + early * base))
    (early * order + late * order - (stock + early * base + late * (base + extra)))

theorem closed (early late order base extra stock : ℕ) :
    opening (phases early late order base extra) - stock =
    loss early late order base extra stock := by
  unfold phases loss
  rw [block]
  have tail := block late (Day.mk (base + extra) order) []
  simp only [List.append_nil, opening, Nat.add_zero] at tail
  rw [tail]
  dsimp
  omega

/-- No solver, randomization or foresight can beat this schedule with
the specified deliveries. Both existence and the lower bound use the
same feasible set, including the same finite storage limit. -/
theorem sharp (early late order base extra stock cap : ℕ)
    (start : stock ≤ cap) (room : size (phases early late order base extra) ≤ cap) :
    let days := phases early late order base extra
    let value := loss early late order base extra stock
    Possible cap days stock value ∧ ∀ n, Possible cap days stock n → value ≤ n := by
  have eq := deficit _ _ stock room
  rw [closed] at eq
  dsimp only
  rw [← eq]
  exact ⟨attained _ _ _ start, fun _ h => optimal h⟩

/-- A quick feasibility test for a target loss. Each inequality is necessary.
Both together are sufficient under the storage hypothesis. -/
theorem budget (early late order base extra stock cap allowed : ℕ)
    (start : stock ≤ cap) (room : size (phases early late order base extra) ≤ cap) :
    (∃ n, Possible cap (phases early late order base extra) stock n ∧ n ≤ allowed) ↔
      early * order ≤ stock + early * base + allowed ∧
      early * order + late * order ≤ stock + early * base + late * (base + extra) + allowed := by
  obtain ⟨achieve, bound⟩ := sharp _ _ _ _ _ _ _ start room
  constructor
  · rintro ⟨n, feasible, hn⟩
    have le := bound n feasible
    unfold loss at le
    omega
  · intro h
    refine ⟨_, achieve, ?_⟩
    unfold loss
    omega

end ResearchLab.QualifiedFlow
