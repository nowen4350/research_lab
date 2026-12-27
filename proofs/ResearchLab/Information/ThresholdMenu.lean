import Std.Tactic

/-! A menu with two substitutable inputs. Action t requires at least t
of the first and at least n-t of the second. Zero denotes declining.
Observe the first count only, before choosing a positive action. -/

namespace ResearchLab.ThresholdMenu

def pick (k : Nat) : List Nat → Nat
  | [] => 0
  | h :: rest => max (if h ≤ k then h else 0) (pick k rest)

theorem available (k : Nat) (ts : List Nat) :
    pick k ts ≤ k ∧ (pick k ts = 0 ∨ pick k ts ∈ ts) := by
  induction ts with
  | nil => simp [pick]
  | cons h ts ih =>
    let v := if h ≤ k then h else 0
    have hv : v ≤ k ∧ (v = 0 ∨ v = h) := by unfold v; split <;> omega
    change max v (pick k ts) ≤ k ∧ _
    refine ⟨Nat.max_le.mpr ⟨hv.1, ih.1⟩, ?_⟩
    rw [pick, List.mem_cons]
    rcases Nat.le_total (pick k ts) v with hle | hle
    · rw [Nat.max_eq_left hle]
      exact hv.2.imp_right Or.inl
    · rw [Nat.max_eq_right hle]
      exact ih.2.imp_right Or.inr

theorem largest (t k : Nat) (ts : List Nat) (h : t ∈ ts) (fits : t ≤ k) :
    t ≤ pick k ts := by
  induction ts with
  | nil => simp at h
  | cons v ts ih =>
    rw [pick]
    rcases List.mem_cons.mp h with hv | hv
    · subst v
      rw [if_pos fits]
      omega
    · have := ih hv
      omega

/-- A rule that only sees k attains the same successes as the best
choice with knowledge of both k and j, for any menu and any joint law. -/
theorem enough (n k j : Nat) (ts : List Nat) :
    (0 < pick k ts ∧ n ≤ pick k ts + j) ↔
      ∃ t ∈ ts, 0 < t ∧ t ≤ k ∧ n ≤ t + j := by
  constructor
  · rintro ⟨hpos, h⟩
    have ⟨le, mem⟩ := available k ts
    exact ⟨_, mem.resolve_left (by omega), hpos, le, h⟩
  · rintro ⟨t, ht, hpos, fit, h⟩
    have := largest t k ts ht fit
    omega

end ResearchLab.ThresholdMenu
