import Std

/-!
A sealed bid buys one public, fixed pair of consecutive slots. Distinct
bidders, nonnegative integer reports. All conflicts and only conflicts are
between consecutive entries. Fees are Clarke pivot payments.
-/
namespace ResearchLab.SlotAuction

/-- Incoming flag means the preceding winner occupies this bidder's first slot.
The last index is total accepted value. Invoices do not enter feasibility. -/
inductive Legal : Bool → List Nat → List Bool → Nat → Prop where
  | nil (busy) : Legal busy [] [] 0
  | skip {bs flags v} (busy b) : Legal false bs flags v →
      Legal busy (b :: bs) (false :: flags) v
  | take {bs flags v} (b) : Legal true bs flags v →
      Legal false (b :: bs) (true :: flags) (b + v)

/-- The incremental value of allowing the first request. -/
def gap : List Nat → Nat
  | [] => 0
  | b :: bs => b - gap bs

/-- Mathematical specification. The executable below avoids recomputing suffixes. -/
def value : List Nat → Nat
  | [] => 0
  | b :: bs => value bs + (b - gap bs)

def best (busy : Bool) (bs : List Nat) : Nat :=
  if busy then value bs - gap bs else value bs

theorem gap_le (bs : List Nat) : gap bs ≤ value bs := by
  cases bs <;> simp [value, gap]

theorem upper {busy bs bits v} (h : Legal busy bs bits v) : v ≤ best busy bs := by
  induction h with
  | nil => simp [best, value]
  | skip busy b _ ih =>
    cases busy <;> simp [best, value, gap] at * <;> omega
  | @take bs bits v b _ ih =>
    have := gap_le bs
    simp [best, value] at *
    omega

-- Begin compiled settlement
/-- Right to left. Save the incremental value strictly after each bidder. -/
def prepare : List Nat → Nat × List (Nat × Nat)
  | [] => (0, [])
  | b :: bs =>
    let (r, rest) := prepare bs
    (b - r, (b, r) :: rest)

/-- Left to right. Skip on a tie in the remaining free suffix. -/
def scan (busy : Bool) (l : Nat) : List (Nat × Nat) → List (Bool × Nat)
  | [] => []
  | (b, r) :: rest =>
    let win := !busy && decide (r < b)
    (win, if win then l + r else 0) :: scan win (b - l) rest

def settle (bs : List Nat) : List (Bool × Nat) :=
  scan false 0 (prepare bs).2
-- End compiled settlement

theorem prepared (bs : List Nat) : (prepare bs).1 = gap bs := by
  induction bs with
  | nil => rfl
  | cons b bs ih => simp [prepare, gap, ih]

theorem saved (b : Nat) (bs : List Nat) :
    (prepare (b :: bs)).2 = (b, gap bs) :: (prepare bs).2 := by
  simp [prepare, prepared]

theorem attain (busy : Bool) (l : Nat) (bs : List Nat) :
    Legal busy bs ((scan busy l (prepare bs).2).map Prod.fst) (best busy bs) := by
  induction bs generalizing busy l with
  | nil => simpa [best, value, gap, prepare, scan] using Legal.nil busy
  | cons b bs ih =>
    rw [saved, scan, List.map_cons]
    cases busy with
    | true =>
      have h : best true (b :: bs) = best false bs := by simp [best, value, gap]
      rw [h]
      exact Legal.skip _ _ (ih false (b - l))
    | false =>
      by_cases pos : gap bs < b
      · have h : best false (b :: bs) = b + best true bs := by
          have := gap_le bs
          simp [best, value]
          omega
        simp only [h, decide_eq_true pos, Bool.not_false, Bool.true_and]
        exact Legal.take _ (ih true (b - l))
      · have h : best false (b :: bs) = best false bs := by
          simp [best, value, Nat.sub_eq_zero_of_le (Nat.le_of_not_gt pos)]
        simp only [h, decide_eq_false pos, Bool.not_false, Bool.true_and]
        exact Legal.skip _ _ (ih false (b - l))

/-- Feasible output and an upper bound against every feasible schedule. -/
theorem optimal (bs : List Nat) :
    Legal false bs ((settle bs).map Prod.fst) (value bs) ∧
    ∀ flags v, Legal false bs flags v → v ≤ value bs :=
  ⟨attain false 0 bs, fun _ _ h => upper h⟩

/-- Splice two paths with a single shared boundary. Left input nearest first. -/
theorem splice (ls rs : List Nat) :
    value (ls.reverse ++ rs) + min (gap ls) (gap rs) = value ls + value rs := by
  induction ls generalizing rs with
  | nil => simp [gap, value]
  | cons a ls ih =>
    rw [List.reverse_cons, List.append_assoc, List.singleton_append]
    have h := ih (a :: rs)
    simp only [value, gap, Nat.min_def] at h ⊢
    split at h <;> split <;> omega

/-- Changing one bid cannot change the threshold, the sum of the two gaps. -/
theorem cut (ls rs : List Nat) (b : Nat) :
    value (ls.reverse ++ b :: rs) =
    value (ls.reverse ++ 0 :: rs) + (b - (gap ls + gap rs)) := by
  have h := splice ls (b :: rs)
  have z := splice ls (0 :: rs)
  simp only [value, gap, Nat.min_def] at h z
  split at h <;> split at z <;> omega

/-- The incoming flag is coherent with marginal values, including ties. -/
def Coherent (busy : Bool) (l r : Nat) : Prop :=
  if busy then r ≤ l else l ≤ r

theorem advance (busy : Bool) (l b r : Nat) (h : Coherent busy l (b-r)) :
    let win := !busy && decide (r < b)
    Coherent win (b-l) r ∧ (if win then l+r ≤ b else b ≤ l+r) := by
  cases busy <;> by_cases t : r < b <;> simp [Coherent, t] at h ⊢ <;> constructor <;> omega

/-- Track one report through a scan with any coherent incoming state. -/
theorem at_focus (xs rs : List Nat) (b l : Nat) (busy : Bool)
    (h : Coherent busy l (gap (xs ++ b :: rs))) :
    let price := xs.foldl (fun a x => x - a) l + gap rs
    ∃ win : Bool,
      (scan busy l (prepare (xs ++ b :: rs)).2)[xs.length]? =
        some (win, if win then price else 0) ∧
      (if win then price ≤ b else b ≤ price) := by
  induction xs generalizing busy l with
  | nil =>
    simp only [List.nil_append, gap] at h
    simp only [List.nil_append, saved, scan, List.length_nil, List.getElem?_cons_zero,
      List.foldl_nil]
    exact ⟨_, rfl, (advance busy l b (gap rs) h).2⟩
  | cons x xs ih =>
    simp only [List.cons_append, gap] at h
    simp only [List.cons_append, saved, scan, List.length_cons, List.getElem?_cons_succ,
      List.foldl_cons]
    exact ih (x-l) _ (advance busy l x _ h).1

theorem left_gap (xs : List Nat) :
    xs.foldl (fun a x => x - a) 0 = gap xs.reverse := by
  suffices ∀ ys, xs.foldl (fun a x => x - a) (gap ys) = gap (xs.reverse ++ ys) by
    simpa [gap] using this []
  induction xs with
  | nil => intro ys; rfl
  | cons x xs ih =>
    intro ys
    simpa only [List.foldl_cons, List.reverse_cons, List.append_assoc,
      List.singleton_append, gap] using ih (x :: ys)

theorem threshold (xs rs : List Nat) (b : Nat) :
    let p := gap xs.reverse + gap rs
    ∃ win : Bool, (settle (xs ++ b :: rs))[xs.length]? =
      some (win, if win then p else 0) ∧ (if win then p ≤ b else b ≤ p) := by
  have h := at_focus xs rs b 0 false (by simp [Coherent])
  simpa only [settle, left_gap] using h

/-- Every invoice is the welfare other buyers could attain if this bidder
reported zero less their realized welfare. Removing a bid leaves slots intact. -/
theorem pivot (xs rs : List Nat) (b : Nat) :
    ∃ (win : Bool) (fee : Nat),
      (settle (xs ++ b :: rs))[xs.length]? = some (win, fee) ∧
      fee + value (xs ++ b :: rs) = value (xs ++ 0 :: rs) + (if win then b else 0) := by
  obtain ⟨win, hw, hc⟩ := threshold xs rs b
  have h := cut xs.reverse rs b
  rw [List.reverse_reverse] at h
  refine ⟨win, _, hw, ?_⟩
  cases win <;> simp at hc ⊢ <;> omega

/-- Signed quasilinear utility. A false winning report can cost more than true value. -/
def utility (v : Nat) (out : Option (Bool × Nat)) : Int :=
  match out with
  | some (true, fee) => (v : Int) - fee
  | _ => 0

/-- Weak dominance for one independent buyer with one fixed request. -/
theorem truthful (xs rs : List Nat) (v bid : Nat) :
    utility v (settle (xs ++ bid :: rs))[xs.length]? ≤
    utility v (settle (xs ++ v :: rs))[xs.length]? := by
  obtain ⟨w, hw, _⟩ := threshold xs rs bid
  obtain ⟨t, ht, ht'⟩ := threshold xs rs v
  rw [hw, ht]
  cases w <;> cases t <;> simp [utility] at ht' ⊢ <;> omega

end ResearchLab.SlotAuction
