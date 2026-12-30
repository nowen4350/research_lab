import ResearchLab.Economics.SlotAuction

/-! How far can a losing bid move a winner's bill? -/
namespace Studies.Sealed

open ResearchLab.SlotAuction

/-- Two bids per block. Only the last bid differs. -/
def book (b z : Nat) : Nat → List Nat
  | 0 => [b,z]
  | k+1 => b :: b :: book b z k

def bills (z : Nat) : Nat → List (Bool × Nat)
  | 0 => [(true,z), (false,0)]
  | k+1 => (true,z) :: (false,0) :: bills z k

theorem right (b z k : Nat) (h : z < b) : gap (book b z k) = b-z := by
  induction k with
  | zero => simp [book, gap]
  | succ k ih =>
    rw [book, gap, gap, ih]
    omega

/-- At every length, a single losing report sets every winning payment. -/
theorem cascade (b z k : Nat) (h : z < b) :
    settle (book b z k) = bills z k := by
  induction k with
  | zero =>
    simp [book, bills, settle, prepare, scan, h]
  | succ k ih =>
    have r : gap (b :: book b z k) = z := by
      rw [gap, right b z k h]
      omega
    rw [book, settle, saved, saved, r]
    simp [scan, bills, h, settle] at ih ⊢
    exact ih

theorem revenue (b z k : Nat) (h : z < b) :
    ((settle (book b z k)).map Prod.snd).sum = (k+1)*z := by
  rw [cascade b z k h]
  induction k with
  | zero => simp [bills]
  | succ k ih => simp [bills, ih, Nat.add_mul, Nat.add_comm]

/-- One other bidder can benefit from the last buyer's weak indifference.
A transfer of 1 from the first winner to that loser makes both better off. -/
theorem coalition :
    settle [10, 10, 10, 8] = [(true,8),(false,0),(true,8),(false,0)] ∧
    settle [10, 10, 10, 2] = [(true,2),(false,0),(true,2),(false,0)] ∧
    utility 10 (settle [10, 10, 10, 8])[0]? <
      utility 10 (settle [10, 10, 10, 2])[0]? - 1 ∧
    utility 8 (settle [10, 10, 10, 8])[3]? <
      utility 8 (settle [10, 10, 10, 2])[3]? + 1 := by decide

end Studies.Sealed
