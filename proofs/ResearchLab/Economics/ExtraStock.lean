import ResearchLab.Economics.DatedSupply

/-! The marginal value of one compatible lot, in units of service.
Only the calendar starting at the delivery deadline is relevant.
A finite tank is sufficient if nothing could spill, even without sales. -/
namespace ResearchLab.ExtraStock
open ResearchLab.DatedSupply

def receipts : List Day → ℕ
  | [] => 0
  | d :: ds => d.incoming + receipts ds

def saved (cap : ℕ) (ds : List Day) (s k : ℕ) : ℕ :=
  miss cap ds s - miss cap ds (s + k)

theorem shortage (cap : ℕ) (ds : List Day) (s : ℕ) :
    total ds - (s + receipts ds) ≤ miss cap ds s := by
  induction ds generalizing s with
  | nil => simp [total]
  | cons d ds ih =>
    have h := ih (carry cap d s)
    simp only [total, receipts, miss, carry] at h ⊢
    omega

/-- With room for all receipts, each extra unit survives until used. -/
theorem remaining (cap : ℕ) (ds : List Day) (s k : ℕ)
    (room : s + k + receipts ds ≤ cap) :
    miss cap ds (s + k) ≤ miss cap ds s - k := by
  induction ds generalizing s k with
  | nil => simp [miss]
  | cons d ds ih =>
    rw [receipts] at room
    have h := ih (carry cap d s) (carry cap d (s+k) - carry cap d s)
      (by unfold carry; omega)
    have add : carry cap d s + (carry cap d (s+k) - carry cap d s) =
        carry cap d (s+k) := by unfold carry; omega
    rw [add] at h
    simp only [miss, carry] at h ⊢
    omega

/-- One aggregate on the remaining calendar plus an upper bound on
opening usable stock. No knowledge of the order of the receipts. -/
theorem bracket (cap : ℕ) (ds : List Day) (s k upper : ℕ)
    (room : s + k + receipts ds ≤ cap) (stock : s ≤ upper) :
    min k (total ds - (upper + receipts ds)) ≤ saved cap ds s k ∧
    saved cap ds s k ≤ k := by
  have low := shortage cap ds s
  have use := remaining cap ds s k room
  have high := marginal cap ds s (s+k)
  unfold saved
  omega

/-- With no spoilage or overflow, moving the same lot earlier on the
same baseline calendar cannot lower its value. The later calculation
starts with the stock left by the original, unaugmented prefix. -/
theorem earlier (cap : ℕ) (xs ys : List Day) (s k : ℕ)
    (room : s + k + receipts (xs ++ ys) ≤ cap) :
    saved cap ys (xs.foldl (fun n d => carry cap d n) s) k ≤ saved cap (xs ++ ys) s k := by
  have tail : ∀ (before : List Day) n,
      miss cap ys (before.foldl (fun z d => carry cap d z) n) ≤ miss cap (before ++ ys) n := by
    intro before
    induction before with
    | nil => exact fun _ => le_rfl
    | cons d ds ih =>
      intro n
      simp only [List.cons_append, List.foldl_cons, miss]
      exact Nat.le_trans (ih _) (Nat.le_add_left _ _)
  have enough := remaining cap (xs ++ ys) s k room
  have past := tail xs s
  have high := marginal cap ys (xs.foldl (fun n d => carry cap d n) s)
    (xs.foldl (fun n d => carry cap d n) s + k)
  unfold saved
  omega

end ResearchLab.ExtraStock
