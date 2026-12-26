import ResearchLab.Economics.Refusal

/-! One interchangeable good. Deliveries are optional up to a daily
limit. A missed order expires. Inventory is lossless, with a capacity
but no separate rate limit. Each unserved unit incurs the same loss.
The service decision does not require assigning an origin to any unit. -/

namespace ResearchLab.DatedSupply

structure Day where
  incoming : ℕ
  order : ℕ

def total : List Day → ℕ
  | [] => 0
  | d :: ds => d.order + total ds

/-- An attainable total of unserved units. The outgoing stock is subject
to the same bound tomorrow. Waste or uncollected supply is allowed. -/
def Possible (cap : ℕ) : List Day → ℕ → ℕ → Prop
  | [], s, n => s ≤ cap ∧ n = 0
  | d :: ds, s, n =>
    s ≤ cap ∧ ∃ delivered next future,
      delivered ≤ d.order ∧ delivered + next ≤ s + d.incoming ∧
      Possible cap ds next future ∧ n = d.order - delivered + future

def carry (cap : ℕ) (d : Day) (s : ℕ) := min cap (s + d.incoming - d.order)

def miss (cap : ℕ) : List Day → ℕ → ℕ
  | [], _ => 0
  | d :: ds, s => (d.order - (s + d.incoming)) + miss cap ds (carry cap d s)

/-- Additional opening stock saves at most the extra units. This also
bounds the possible benefit of deliberately withholding a delivery. -/
theorem marginal (cap : ℕ) (ds : List Day) (s t : ℕ) :
    miss cap ds s ≤ miss cap ds t + (t - s) := by
  induction ds generalizing s t with
  | nil => simp [miss]
  | cons d ds ih =>
    have h := ih (carry cap d s) (carry cap d t)
    simp only [miss, carry] at h ⊢
    omega

theorem attained (cap : ℕ) (ds : List Day) (s : ℕ) (hs : s ≤ cap) :
    Possible cap ds s (miss cap ds s) := by
  induction ds generalizing s with
  | nil => simp [Possible, miss, hs]
  | cons d ds ih =>
    rw [Possible, miss]
    refine ⟨hs, min d.order (s + d.incoming), carry cap d s, _,
      Nat.min_le_left _ _, ?_, ih _ (Nat.min_le_left _ _), ?_⟩
    · unfold carry
      omega
    · omega

theorem optimal {cap s n : ℕ} {ds : List Day} (h : Possible cap ds s n) :
    miss cap ds s ≤ n := by
  induction ds generalizing s n with
  | nil => simp [miss]
  | cons d ds ih =>
    rw [Possible] at h
    obtain ⟨_, served, next, future, hd, hstock, ht, hn⟩ := h
    have hnext : next ≤ cap := by cases ds <;> rw [Possible] at ht <;> exact ht.1
    have hopt := ih ht
    have hcost := marginal cap ds (carry cap d s) next
    simp only [miss, carry] at hcost ⊢
    omega

theorem within (cap : ℕ) (ds : List Day) (s : ℕ) :
    miss cap ds s ≤ total ds := by
  induction ds generalizing s with
  | nil => simp [miss]
  | cons d ds ih =>
    have h := ih (carry cap d s)
    rw [miss,total]
    omega

/-- Minimal opening inventory needed, allowing a sufficiently large tank. -/
def opening : List Day → ℕ
  | [] => 0
  | d :: ds => d.order + opening ds - d.incoming

/-- Peak required inventory, including the opening boundary. -/
def size : List Day → ℕ
  | [] => 0
  | d :: ds => max (opening (d :: ds)) (size ds)

theorem peak (ds : List Day) : opening ds ≤ size ds := by
  cases ds with
  | nil => exact Nat.le_refl _
  | cons d ds => exact Nat.le_max_left _ _

theorem full (ds : List Day) (cap s : ℕ) (hs : s ≤ cap) :
    miss cap ds s = 0 ↔ opening ds ≤ s ∧ size ds ≤ cap := by
  induction ds generalizing s with
  | nil => simp [miss, opening, size]
  | cons d ds ih =>
    rw [miss, Nat.add_eq_zero_iff, ih (carry cap d s) (Nat.min_le_left _ _), size, opening]
    have h := peak ds
    unfold carry
    omega

/-- Sharp at both boundaries. The same schedule attains both minima. -/
theorem feasible (ds : List Day) (cap s : ℕ) :
    Possible cap ds s 0 ↔ opening ds ≤ s ∧ s ≤ cap ∧ size ds ≤ cap := by
  constructor
  · intro h
    have hs : s ≤ cap := by cases ds <;> rw [Possible] at h <;> exact h.1
    have e := (full ds cap s hs).mp (Nat.eq_zero_of_le_zero (optimal h))
    exact ⟨e.1,hs,e.2⟩
  · rintro ⟨ho,hs,hk⟩
    have h := attained cap ds s hs
    rwa [(full ds cap s hs).mpr ⟨ho,hk⟩] at h

theorem tight (ds : List Day) : Possible (size ds) ds (opening ds) 0 :=
  (feasible _ _ _).mpr ⟨Nat.le_refl _, peak _, Nat.le_refl _⟩

open ResearchLab.Refusal ResearchLab.Relief

/-- Enter the pressure game with usable supply only. Linear losses on
missed units and the sender's incentive assumptions remain hypotheses. -/
theorem deterrence (m : Terms) (ds : List Day) (cap s t : ℕ)
    (hs : s ≤ cap) (hd : m.demand = total ds)
    (hc : 0 < m.cost) (hp : m.entry < m.prize)
    (hk : 0 < m.keep (miss cap ds s))
    (ht : m.keep (miss cap ds s) ≤ m.entry ↔ miss cap ds s ≤ t) :
    starts (contest m (total ds - miss cap ds s)) = false ↔
    ∃ n, Possible cap ds s n ∧ n ≤ min (absorb m) t := by
  have h := within cap ds s
  have e : m.demand - (total ds - miss cap ds s) = miss cap ds s := by omega
  rw [deter _ _ t hc hp (by rwa [e]) (by rwa [e])]
  unfold necessary
  constructor
  · intro ha
    exact ⟨_, attained _ _ _ hs, by omega⟩
  · rintro ⟨n,hn,small⟩
    have bound := optimal hn
    omega

end ResearchLab.DatedSupply
