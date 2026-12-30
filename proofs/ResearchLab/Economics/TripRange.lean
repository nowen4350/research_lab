import ResearchLab.Economics.TripBlocks

/-!
Once the buyer names a price ceiling, any feasible plan under that ceiling
can be chosen. Compute the least and most spare trips across this whole set.
Both decisions reduce to the earlier minimum-bill planner.
-/
namespace ResearchLab.Trips.Range

variable (m : Menu) (o : Order) (cash : Nat)

def allowed (z : Plan) : Prop := feasible m o z ∧ bill m z ≤ cash

def affordable : Decidable (∃ z, allowed m o cash z) := by
  let s := Blocks.solve m o
  have h := s.property
  cases e : s.val with
  | none =>
    rw [e] at h
    exact isFalse (fun ⟨z, hz⟩ => h z hz.1)
  | some z =>
    rw [e] at h
    if ok : bill m z ≤ cash then exact isTrue ⟨z, h.1, ok⟩
    else exact isFalse (fun ⟨w, hw⟩ => ok (Nat.le_trans (h.2 _ hw.1) hw.2))

/-- Force at least l X trips and cap X at h by subtracting prepaid trips. -/
def tailOrder (l h : Nat) : Order :=
  ⟨o.demand - m.a*l, o.trips - l, min o.xCap h - l, o.yCap⟩

def between (l h : Nat) : Decidable (∃ z, allowed m o cash z ∧ l ≤ z.1 ∧ z.1 ≤ h) := by
  if pre : l ≤ min o.xCap h ∧ l ≤ o.trips ∧ m.u*l ≤ cash then
    have cap := Nat.le_min.mp pre.1
    match affordable m (tailOrder m o l h) (cash - m.u*l) with
    | isTrue yes =>
      apply isTrue
      obtain ⟨⟨x,y⟩, ok⟩ := yes
      simp only [allowed, feasible, tailOrder, bill] at ok
      refine ⟨(l+x,y), ?_⟩
      simp only [allowed, feasible, bill, Nat.mul_add]
      omega
    | isFalse no =>
      apply isFalse
      rintro ⟨⟨x,y⟩,ok⟩
      simp only [allowed, feasible, bill] at ok
      apply no
      refine ⟨(x-l,y), ?_⟩
      have load := Nat.mul_le_mul_left m.a (show l ≤ x by omega)
      have pay := Nat.mul_le_mul_left m.u (show l ≤ x by omega)
      simp only [allowed, feasible, tailOrder, bill, Nat.mul_sub]
      omega
  else
    apply isFalse
    rintro ⟨⟨x,y⟩,ok⟩
    simp only [allowed, feasible, bill] at ok
    have := Nat.mul_le_mul_left m.u (show l ≤ x by omega)
    omega

/-- A carrier can add Y trips up to r total when the caps and price permit it.
The last inequality is linear in x, even if x already exceeds r. -/
theorem extend (r : Nat) :
    (∃ z, allowed m o cash z ∧ r ≤ z.1 + z.2) ↔
      r ≤ o.trips ∧ ∃ z, allowed m o cash z ∧ r ≤ z.1 + o.yCap ∧
        m.u*z.1 + m.v*r ≤ cash + m.v*z.1 := by
  constructor
  · rintro ⟨⟨x,y⟩, ok, enough⟩
    have h := Nat.mul_le_mul_left m.v enough
    simp only [allowed, feasible, bill, Nat.mul_add] at h ok
    exact ⟨Nat.le_trans enough ok.1.2.2.1, (x,y), ok,
      Nat.le_trans enough (Nat.add_le_add_left ok.1.2.1 _), by dsimp at *; omega⟩
  · rintro ⟨room, ⟨x,y⟩, ok, space, pay⟩
    by_cases done : r ≤ x+y
    · exact ⟨(x,y), ok, done⟩
    · refine ⟨(x,r-x), ?_⟩
      have load := Nat.mul_le_mul_left m.b (show y ≤ r-x by omega)
      have v := Nat.mul_le_mul_left m.v (show x ≤ r by omega)
      simp only [allowed, feasible, bill, Nat.mul_sub] at load ok space pay ⊢
      omega

def low (r : Nat) : Nat :=
  max (r - o.yCap) (if m.u < m.v then ceilDiv (m.v*r - cash) (m.v - m.u) else 0)

def high (r : Nat) : Nat :=
  if m.v < m.u then min o.xCap ((cash - m.v*r)/(m.u - m.v)) else o.xCap

theorem band (r x : Nat) (cap : x ≤ o.xCap) :
    (r ≤ x + o.yCap ∧ m.u*x + m.v*r ≤ cash + m.v*x) ↔
    (m.u < m.v ∨ m.v*r ≤ cash) ∧ low m o cash r ≤ x ∧ x ≤ high m o cash r := by
  unfold low high
  rw [Nat.max_le]
  split
  · rename_i lt
    have scaled := Nat.mul_le_mul_right x (Nat.le_of_lt lt)
    rw [ceil_le (Nat.sub_pos_of_lt lt), Nat.sub_mul, if_neg (by omega : ¬m.v < m.u)]
    omega
  · rename_i ge
    split
    · rename_i lt
      have scaled := Nat.mul_le_mul_right x (Nat.le_of_lt lt)
      rw [Nat.le_min, Nat.le_div_iff_mul_le (Nat.sub_pos_of_lt lt), Nat.mul_comm x, Nat.sub_mul]
      omega
    · rw [show m.u = m.v by omega]
      omega

def many (r : Nat) : Decidable (∃ z, allowed m o cash z ∧ r ≤ z.1+z.2) := by
  if ready : r ≤ o.trips ∧ (m.u < m.v ∨ m.v*r ≤ cash) then
    match between m o cash (low m o cash r) (high m o cash r) with
    | isTrue yes =>
      apply isTrue
      obtain ⟨z, ok, room⟩ := yes
      exact (extend m o cash r).mpr ⟨ready.1, z, ok, (band m o cash r z.1 ok.1.1).mpr ⟨ready.2, room⟩⟩
    | isFalse no =>
      apply isFalse
      intro h
      obtain ⟨_, z, ok, room⟩ := (extend m o cash r).mp h
      exact no ⟨z, ok, ((band m o cash r z.1 ok.1.1).mp room).2⟩
  else
    apply isFalse
    intro h
    obtain ⟨total, z, ok, room⟩ := (extend m o cash r).mp h
    exact ready ⟨total, ((band m o cash r z.1 ok.1.1).mp room).1⟩

def spare (z : Plan) := o.trips - (z.1 + z.2)

def save (r : Nat) : Decidable (∃ z, allowed m o cash z ∧ r ≤ spare o z) := by
  if room : r ≤ o.trips then
    match affordable m {o with trips := o.trips-r} cash with
    | isTrue yes =>
      apply isTrue
      obtain ⟨z, ok⟩ := yes
      refine ⟨z, ?_⟩
      simp only [allowed, feasible, spare] at ok ⊢
      exact ⟨⟨⟨ok.1.1,ok.1.2.1,by omega,ok.1.2.2.2⟩,ok.2⟩,by omega⟩
    | isFalse no =>
      apply isFalse
      rintro ⟨z, ok, free⟩
      apply no
      refine ⟨z, ?_⟩
      simp only [allowed, feasible, spare] at ok free ⊢
      exact ⟨⟨ok.1.1,ok.1.2.1,by omega,ok.1.2.2.2⟩,ok.2⟩
  else
    apply isFalse
    rintro ⟨z, _, free⟩
    unfold spare at free
    omega

/-- Midpoint search between an attainable number and an unattainable one. -/
def edge (P : Nat → Prop) (test : ∀ r, Decidable (P r))
    (a b : Nat) (lt : a < b) (ok : P a) (bad : ¬ P b) :
    {k : Nat // P k ∧ ¬ P (k+1)} :=
  if eq : b = a+1 then ⟨a, ok, eq ▸ bad⟩
  else
    let mid := (a+b)/2
    match test mid with
    | isTrue yes => edge P test mid b (by omega) yes bad
    | isFalse no => edge P test a mid (by omega) ok no
termination_by b-a
decreasing_by all_goals omega

def peak (score : Plan → Nat) (bound : ∀ z, allowed m o cash z → score z ≤ o.trips)
    (test : ∀ r, Decidable (∃ z, allowed m o cash z ∧ r ≤ score z))
    (existsPlan : ∃ z, allowed m o cash z) :
    {k : Nat // (∃ z, allowed m o cash z ∧ score z = k) ∧
      ∀ z, allowed m o cash z → score z ≤ k} := by
  let P (r : Nat) := ∃ z, allowed m o cash z ∧ r ≤ score z
  have start : P 0 := by
    obtain ⟨z,h⟩ := existsPlan
    exact ⟨z,h,Nat.zero_le _⟩
  have stop : ¬ P (o.trips+1) := by
    rintro ⟨z,h,higher⟩
    exact Nat.not_succ_le_self _ (Nat.le_trans higher (bound z h))
  let k := edge P test 0 (o.trips+1) (Nat.zero_lt_succ _) start stop
  have upper (z : Plan) (h : allowed m o cash z) : score z ≤ k.val := by
    exact Nat.le_of_not_gt (fun above => k.property.2 ⟨z,h,above⟩)
  refine ⟨k.val, ?_, upper⟩
  obtain ⟨z, ok, good⟩ := k.property.1
  exact ⟨z, ok, Nat.le_antisymm (upper z ok) good⟩

def endpoints : Option (Nat × Nat) → Prop
  | none => ¬ ∃ z, allowed m o cash z
  | some (l,h) =>
    (∃ z, allowed m o cash z ∧ spare o z = l) ∧
    (∃ z, allowed m o cash z ∧ spare o z = h) ∧
    ∀ z, allowed m o cash z → l ≤ spare o z ∧ spare o z ≤ h

/-- The minimum spare capacity is guaranteed, the maximum requires control.
The endpoints are both attained. Intermediate counts can have gaps. -/
def solve : {ans : Option (Nat × Nat) // endpoints m o cash ans} := by
  match affordable m o cash with
  | isFalse no => exact ⟨none, no⟩
  | isTrue yes =>
    let busy := peak m o cash (fun z => z.1+z.2) (fun _ ok => ok.1.2.2.1) (many m o cash) yes
    let free := peak m o cash (spare o) (fun z _ => Nat.sub_le _ _) (save m o cash) yes
    refine ⟨some (o.trips - busy.val, free.val), ?_, free.property.1, ?_⟩
    · obtain ⟨z,ok,h⟩ := busy.property.1
      exact ⟨z,ok,by unfold spare; rw [h]⟩
    · intro z ok
      exact ⟨Nat.sub_le_sub_left (busy.property.2 z ok) _, free.property.2 z ok⟩

end ResearchLab.Trips.Range
