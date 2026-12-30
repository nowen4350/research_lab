import ResearchLab.Economics.TripRange

/-!
Teaching companion to the reserve study. The required number of spare trips
is given. Solve for every price ceiling that would protect it.
-/
open ResearchLab.Trips

namespace Studies.TripQuote

/-- A ceiling must buy at least one plan. Every plan within it must leave
enough trips for the later customer. -/
def safe (m : Menu) (o : Order) (need cash : Nat) : Prop :=
  (∃ z, Range.allowed m o cash z) ∧
    ∀ z, Range.allowed m o cash z → need ≤ Range.spare o z

/-- none means no price works. A missing upper endpoint means unbounded. -/
def contains (window : Option (Nat × Option Nat)) (cash : Nat) : Prop :=
  match window with
  | none => False
  | some (lo,none) => lo ≤ cash
  | some (lo,some hi) => lo ≤ cash ∧ cash ≤ hi

/-- The input includes neither a proposed price nor a bound on the answer.
Search for the first failure with the already proved carrier decision. -/
def find (m : Menu) (o : Order) (need : Nat) :
    {w : Option (Nat × Option Nat) // ∀ k, safe m o need k ↔ contains w k} := by
  let best := Blocks.solve m o
  have opt := best.property
  cases eq : best.val with
  | none =>
    rw [eq] at opt
    refine ⟨none, fun k => ⟨?_,fun h => False.elim h⟩⟩
    rintro ⟨⟨z,ok,_⟩,_⟩
    exact opt z ok
  | some z =>
    rw [eq] at opt
    let lo := bill m z
    let limit := m.u*o.xCap + m.v*o.yCap
    let guard (k : Nat) := ∀ t, Range.allowed m o k t → need ≤ Range.spare o t
    have cap (t : Plan) (ok : feasible m o t) : bill m t ≤ limit :=
      Nat.add_le_add (Nat.mul_le_mul_left m.u ok.1) (Nat.mul_le_mul_left m.v ok.2.1)
    have mono {k l : Nat} (le : k ≤ l) (good : guard l) : guard k :=
      fun t h => good t ⟨h.1,Nat.le_trans h.2 le⟩
    have splitSafe (k : Nat) : safe m o need k ↔ lo ≤ k ∧ guard k := by
      constructor
      · rintro ⟨⟨t,ok,price⟩,good⟩
        exact ⟨Nat.le_trans (opt.2 t ok) price,good⟩
      · rintro ⟨ok,good⟩
        exact ⟨⟨z,opt.1,ok⟩,good⟩
    let test : (k : Nat) → Decidable (guard k) := fun k => by
      match Range.many m o k (o.trips+1-need) with
      | isTrue yes =>
        apply isFalse
        obtain ⟨t,ok,used⟩ := yes
        intro good
        have first := ok.1.2.2.1
        have enough := good t ok
        unfold Range.spare at enough
        omega
      | isFalse no =>
        apply isTrue
        intro t ok
        have bound : ¬ o.trips+1-need ≤ t.1+t.2 := fun bad => no ⟨t,ok,bad⟩
        unfold Range.spare
        omega
    match test lo with
    | isFalse bad =>
      refine ⟨none, ?_⟩
      intro k
      rw [splitSafe]
      exact ⟨fun h => bad (mono h.1 h.2),fun h => False.elim h⟩
    | isTrue good =>
      match test limit with
      | isTrue all =>
        refine ⟨some (lo,none), ?_⟩
        intro k
        rw [splitSafe]
        exact ⟨fun h => h.1,fun enough =>
          ⟨enough,fun t ok => all t ⟨ok.1, cap t ok.1⟩⟩⟩
      | isFalse fail =>
        have lt : lo < limit := Nat.lt_of_not_le (fun le => fail (mono le good))
        let high := Range.edge guard test lo limit lt good fail
        refine ⟨some (lo,some high.val), ?_⟩
        intro k
        rw [splitSafe]
        constructor
        · rintro ⟨enough,ok⟩
          exact ⟨enough,Nat.le_of_not_gt (fun greater => high.property.2 (mono greater ok))⟩
        · rintro ⟨enough,ok⟩
          exact ⟨enough,mono ok high.property.1⟩

theorem exact_window (m : Menu) (o : Order) (need cash : Nat) :
    safe m o need cash ↔ contains (find m o need).val cash :=
  (find m o need).property cash

end Studies.TripQuote
