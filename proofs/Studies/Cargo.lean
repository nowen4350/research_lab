import ResearchLab.Economics.Attribution

/-! January to December 2025, kg, cumulative. Match HS 740311 to DRC cathodes.
Assume zero opening stock, receipts available within month, storage and free
reassignment. The year alone cannot identify any contract. -/
namespace Studies.Cargo

open ResearchLab.Attribution

def receipts : Curve 11 := fun i =>
  [2614850,5199950,13923610,24840110,63898610,106522210,
   133995310,164832869,173321884,173826726,173826726,187324211][i.val]'(by exact i.isLt)

def pair : Curve 11 := fun i =>
  [17185030,30051490,48601720,60918560,74389860,87059700,
   109479830,130602770,155475070,181263300,207450770,238375010][i.val]'(by exact i.isLt)

def trio : Curve 11 := fun i =>
  [26389930,46218970,72990350,92593970,110788270,136478340,
   168333830,197456380,230949670,264600760,298583340,337189760][i.val]'(by exact i.isLt)

def cmoc : Curve 11 := fun i =>
  [18626970,100584320,149339120,203872340,265055630,333827070,
   409041220,467972240,535468940,601468670,667577230,737646630][i.val]'(by exact i.isLt)

def comparison : List (String × List Nat) :=
  [("receipts",List.ofFn receipts),
   ("pair",List.ofFn pair),
   ("trio",List.ofFn trio),
   ("cmoc",List.ofFn cmoc),
   ("prefix",[164832869,130602770,109479830,87059700,187324211,238375010]),
   ("reserve",[34230099,55353039,77773169]),
   ("next",[92417815,78676180,109595283,140632290]),
   ("landing",[12143000,2946000,9841000,6895000]),
   ("threshold",[2847442030,1353005650,110344540,96036490])]

set_option maxRecDepth 4096
set_option maxHeartbeats 1500000

theorem cumulative : rising receipts := by unfold rising; decide

theorem gap (k : Nat) :
    split receipts pair cmoc k ↔ 34230099 ≤ k ∧ k ≤ 187324211 := by
  rw [attainable _ _ _ cumulative (by decide)]
  constructor
  · rintro ⟨hk,hs⟩
    have cut := hs 7
    change k ≤ 187324211 at hk
    change 164832869 ≤ 130602770 + k at cut
    omega
  · rintro ⟨h,kmax⟩
    have le : ∀ i, receipts i ≤ pair i + 34230099 := by decide
    exact ⟨kmax,fun i => Nat.le_trans (le i) (Nat.add_le_add_left h _)⟩

theorem open_range (k : Nat) : split receipts trio cmoc k ↔ k ≤ 187324211 :=
  unidentified receipts trio cmoc cumulative (by decide) (by decide) k

theorem timing :
    187324211 ≤ (238375010 : Nat) ∧ 109595283 ≤ (140632290 : Nat) ∧
    164832869-109479830 = (55353039 : Nat) ∧
    164832869-87059700 = (77773169 : Nat) ∧
    92417815-78676180 = (13741635 : Nat) := by decide

/-- Classification switches, allowing both an expansive and a stricter screen. -/
theorem controls :
    2*2946000 < (12143000 : Nat) ∧ 12143000 < (2*9841000 : Nat) ∧
    9841000-2946000 = (6895000 : Nat) ∧
    2*1353005650 < (2847442030 : Nat) ∧
    2847442030 < (2*(1353005650+110344540) : Nat) ∧
    2*(1353005650+110344540-96036490) < (2847442030 : Nat) := by decide

end Studies.Cargo
