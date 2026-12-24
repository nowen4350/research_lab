import ResearchLab.Economics.Capital

/-! Earlier design release, a fee cut and a supply interruption on one line.
Every unit needs a released design and one other dated input. Slots expire. -/

namespace ResearchLab.DeliveryWindow

open ResearchLab.Flow

/-- Most units accepted by period n. Designs follow a, the other input follows
s, slots follow c, and m caps the units that money, kits and orders allow. -/
def accepted (a s c : Nat → Nat) (n m : Nat) : Nat :=
  min m (min (greedy a c n) (greedy s c n))

/-- Meeting each arrival calendar separately is enough to meet both together. -/
theorem accepted_iff (a s c : Nat → Nat) (n m q : Nat) :
    (∃ d, Feasible a c n d ∧ Feasible s c n d ∧ d n = q ∧ q ≤ m) ↔
      q ≤ accepted a s c n m := by
  unfold accepted
  constructor
  · rintro ⟨d, ha, hs, rfl, hm⟩
    have := optimal ha
    have := optimal hs
    omega
  · intro h
    refine ⟨fun t => min (min (greedy a c t) (greedy s c t)) q, ?_, ?_, ?_, by omega⟩
    · constructor
      · simp [greedy]
      · intro t _
        have ha := available a c t
        have hs := available s c t
        simp only [greedy, total]
        omega
    · constructor
      · simp [greedy]
      · intro t _
        have ha := available a c t
        have hs := available s c t
        simp only [greedy, total]
        omega
    · show min (min (greedy a c n) (greedy s c n)) q = q
      omega

theorem total_mono (x : Nat → Nat) (i k : Nat) : total x i ≤ total x (i + k) := by
  induction k with
  | zero => exact Nat.le_refl _
  | succ k ih => rw [← Nat.add_assoc, total]; omega

theorem greedy_mono {a b c d : Nat → Nat} {n : Nat}
    (jobs : ∀ t ≤ n, total a t ≤ total b t) (slots : ∀ t < n, c t ≤ d t) :
    greedy a c n ≤ greedy b d n := by
  induction n with
  | zero => simp [greedy]
  | succ n ih =>
    have prev := ih (fun t h => jobs t (by omega)) (fun t h => slots t (by omega))
    have now := jobs (n+1) (by omega)
    have slot := slots n (by omega)
    simp only [greedy]
    omega

/-- In any one state of the world at most one of the two single changes helps. -/
theorem one_binds (a b s c : Nat → Nat) (n m m' : Nat)
    (release : accepted a s c n m < accepted b s c n m) :
    accepted a s c n m' ≤ accepted a s c n m := by
  unfold accepted at *
  omega

/-- The joint gain is at least the sum of the two separate gains. -/
theorem joint_gain (a b s c : Nat → Nat) (n m m' : Nat) (cheaper : m ≤ m')
    (earlier : ∀ t ≤ n, total a t ≤ total b t) :
    accepted a s c n m' + accepted b s c n m ≤ accepted b s c n m' + accepted a s c n m := by
  have := greedy_mono (c := c) earlier (fun _ _ => Nat.le_refl _)
  unfold accepted
  omega

/-- No interruption, on any date, raises the gain from a fee cut. -/
theorem fee_gain_falls (a s s' c c' : Nat → Nat) (n m m' : Nat) (cheaper : m ≤ m')
    (delay : ∀ t ≤ n, total s' t ≤ total s t) (loss : ∀ t < n, c' t ≤ c t) :
    accepted a s' c' n m' + accepted a s c n m ≤ accepted a s c n m' + accepted a s' c' n m := by
  have := greedy_mono (a := a) (fun _ _ => Nat.le_refl _) loss
  have := greedy_mono delay loss
  unfold accepted
  omega

/-- Delay of another required input never raises the gain from earlier release. -/
theorem input_delay (a b s s' c : Nat → Nat) (n m : Nat)
    (earlier : ∀ t ≤ n, total a t ≤ total b t) (delay : ∀ t ≤ n, total s' t ≤ total s t) :
    accepted b s' c n m + accepted a s c n m ≤ accepted b s c n m + accepted a s' c n m := by
  have := greedy_mono (c := c) earlier (fun _ _ => Nat.le_refl _)
  have := greedy_mono (c := c) delay (fun _ _ => Nat.le_refl _)
  unfold accepted
  omega

/-- Two offers at one price, chosen once. Fee relief raises the cap to m' and
earlier release moves a to b. In a known state the old plan's date limit
settles the comparison. -/
theorem choice_iff (a b s c : Nat → Nat) (n m m' : Nat) (relief : m < m')
    (earlier : ∀ t ≤ n, total a t ≤ total b t) :
    accepted a s c n m' ≤ accepted b s c n m ↔ min (greedy a c n) (greedy s c n) ≤ m := by
  have := greedy_mono (c := c) earlier (fun _ _ => Nat.le_refl _)
  unfold accepted
  omega

/-- Checking the uninterrupted state covers every interruption, listed or not.
If no interruption is itself possible, the test is also necessary. -/
theorem every_interruption_iff (a b s c : Nat → Nat) (n m m' : Nat) (relief : m < m')
    (earlier : ∀ t ≤ n, total a t ≤ total b t) :
    (∀ s' c' : Nat → Nat, (∀ t ≤ n, total s' t ≤ total s t) → (∀ t < n, c' t ≤ c t) →
      accepted a s' c' n m' ≤ accepted b s' c' n m) ↔
    min (greedy a c n) (greedy s c n) ≤ m := by
  constructor
  · intro h
    exact (choice_iff a b s c n m m' relief earlier).mp
      (h s c (fun _ _ => Nat.le_refl _) (fun _ _ => Nat.le_refl _))
  · intro h s' c' delay loss
    apply (choice_iff a b s' c' n m m' relief earlier).mpr
    have := greedy_mono (a := a) (fun _ _ => Nat.le_refl _) loss
    have := greedy_mono delay loss
    omega

/-- For any nonempty list of states, earlier release guarantees at least as many
units as fee relief exactly when some state holds the old plan to its cap. -/
theorem guarantee_iff {ι : Type} [Nonempty ι] (a b : Nat → Nat) (s c : ι → Nat → Nat)
    (n m m' : Nat) (relief : m < m') (earlier : ∀ t ≤ n, total a t ≤ total b t) :
    (∀ q, (∀ i, q ≤ accepted a (s i) (c i) n m') → ∀ i, q ≤ accepted b (s i) (c i) n m) ↔
      ∃ i, min (greedy a (c i) n) (greedy (s i) (c i) n) ≤ m := by
  constructor
  · intro h
    refine Classical.byContradiction fun none => ?_
    have all : ∀ i, m < min (greedy a (c i) n) (greedy (s i) (c i) n) :=
      fun i => Nat.lt_of_not_le fun low => none ⟨i, low⟩
    obtain ⟨i⟩ := ‹Nonempty ι›
    have := h (m + 1) (fun j => by have := all j; unfold accepted; omega) i
    unfold accepted at this
    omega
  · rintro ⟨i, low⟩ q fee j
    have := fee i
    have := fee j
    have := greedy_mono (c := c j) earlier (fun _ _ => Nat.le_refl _)
    unfold accepted at *
    omega

/-- If the last arrival comes at the start of period r, only the slot total
from r on matters. That period's own slots count. -/
theorem after_last (a c : Nat → Nat) (r k j : Nat) (done : ∀ t, r < t → total a t = j) :
    greedy a c (r + (k + 1)) + total c r =
      min (j + total c r) (greedy a c r + total c (r + (k + 1))) := by
  induction k with
  | zero =>
    have last := done (r + 1) (by omega)
    simp only [Nat.zero_add]
    rw [greedy, last]
    simp only [total]
    omega
  | succ k ih =>
    have last := done (r + (k + 1) + 1) (by omega)
    rw [← Nat.add_assoc r (k + 1) 1, greedy, last]
    simp only [total] at ih ⊢
    omega

theorem same_prefix {c c' : Nat → Nat} {r : Nat} (same : ∀ t < r, c' t = c t) :
    total c' r = total c r ∧ ∀ a, greedy a c' r = greedy a c r := by
  induction r with
  | zero => simp [total, greedy]
  | succ r ih =>
    have h := ih (fun t ht => same t (by omega))
    have e := same r (by omega)
    exact ⟨by simp only [total, h.1, e], fun a => by simp only [greedy, h.2 a, e]⟩

/-- Arithmetic form of an accepted total after the last arrival. -/
theorem tail_form {ga gs x z j l m p k τ : Nat} (hk : k = p + τ)
    (ha : ga + p = min (j + p) (x + k)) (hs : gs + p = min (l + p) (z + k)) :
    min m (min ga gs) = min (min m (min j l)) (min x z + τ) := by
  have ea : ga = min j (x + τ) := by omega
  have es : gs = min l (z + τ) := by omega
  rw [ea, es]
  omega

theorem tail_gain {X u v σ τ : Nat} (up : u ≤ v) (fewer : σ ≤ τ) :
    min X (v + τ) + min X (u + σ) ≤ min X (v + σ) + min X (u + τ) := by
  omega

/-- Slots lost only once every release and every other input has arrived never
lower the gain from earlier release. The last arrivals come at the start of
period r and its own slots may be lost. Earlier releases may be staggered. -/
theorem late_loss (a b s c c' : Nat → Nat) (r k m j l : Nat)
    (earlier : ∀ t ≤ r, total a t ≤ total b t)
    (doneA : ∀ t, r < t → total a t = j) (doneB : ∀ t, r < t → total b t = j)
    (doneS : ∀ t, r < t → total s t = l)
    (same : ∀ t < r, c' t = c t) (less : total c' (r+(k+1)) ≤ total c (r+(k+1))) :
    accepted b s c (r+(k+1)) m + accepted a s c' (r+(k+1)) m ≤
      accepted b s c' (r+(k+1)) m + accepted a s c (r+(k+1)) m := by
  obtain ⟨pre, start⟩ := same_prefix same
  have order := greedy_mono (c := c) earlier (fun _ _ => Nat.le_refl _)
  have a1 := after_last a c r k j doneA
  have b1 := after_last b c r k j doneB
  have s1 := after_last s c r k l doneS
  have a2 := after_last a c' r k j doneA
  have b2 := after_last b c' r k j doneB
  have s2 := after_last s c' r k l doneS
  have grow := total_mono c' r (k+1)
  have grow' := total_mono c r (k+1)
  rw [start, pre] at a2 b2 s2
  rw [pre] at grow
  obtain ⟨τ, h1⟩ := Nat.exists_eq_add_of_le grow'
  obtain ⟨σ, h2⟩ := Nat.exists_eq_add_of_le grow
  have fewer : σ ≤ τ := by clear a1 b1 s1 a2 b2 s2; omega
  have up : min (greedy a c r) (greedy s c r) ≤ min (greedy b c r) (greedy s c r) := by
    clear a1 b1 s1 a2 b2 s2
    omega
  unfold accepted
  rw [tail_form h1 a1 s1, tail_form h1 b1 s1, tail_form h2 a2 s2, tail_form h2 b2 s2]
  exact tail_gain up fewer

/-- Slots lost before the first original release leave the original plan intact
and never raise the gain from earlier release. -/
theorem early_loss (a b s c c' : Nat → Nat) (r n m : Nat) (inside : r ≤ n)
    (none : total a r = 0) (less : ∀ t < n, c' t ≤ c t)
    (same : ∀ t, r ≤ t → t < n → c' t = c t) :
    accepted a s c' n m = accepted a s c n m ∧
    accepted b s c' n m ≤ accepted b s c n m := by
  have refl (x : Nat → Nat) : ∀ t ≤ n, total x t ≤ total x t := fun _ _ => Nat.le_refl _
  have ga := greedy_mono (refl a) less
  have gb := greedy_mono (refl b) less
  have gs := greedy_mono (refl s) less
  have tail : ∀ j, r ≤ j → j ≤ n → total c' j + total c r = total c j + total c' r := by
    intro j hr
    obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hr
    clear hr
    induction k with
    | zero => intro _; simp only [Nat.add_zero]; omega
    | succ k ih =>
      intro hn
      have := ih (by omega)
      have := same (r+k) (by omega) (by omega)
      rw [← Nat.add_assoc]
      simp only [total]
      omega
  have mono (x : Nat → Nat) (i j : Nat) (h : i ≤ j) : total x i ≤ total x j := by
    obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le h
    exact total_mono x i k
  have whole := tail n inside (Nat.le_refl _)
  have capA := (deadline_iff a c n _).mp (Nat.le_refl _)
  have cut := capA r inside
  have keepA : greedy a c n ≤ greedy a c' n := by
    apply (deadline_iff _ _ _ _).mpr
    intro t ht
    have := capA t ht
    by_cases h : r ≤ t
    · have := tail t h ht
      omega
    · have := mono c' t r (by omega)
      omega
  have keepS : min (greedy a c n) (greedy s c n) ≤ greedy s c' n := by
    apply (deadline_iff _ _ _ _).mpr
    intro t ht
    have := (deadline_iff s c n _).mp (Nat.le_refl _) t ht
    by_cases h : r ≤ t
    · have := tail t h ht
      omega
    · have := mono c' t r (by omega)
      omega
  unfold accepted
  constructor <;> omega

/-- If output already uses every other input that arrived in time, no earlier
design and no larger budget adds a unit. -/
theorem input_ceiling (a b s c : Nat → Nat) (n m m' : Nat)
    (full : total s n ≤ accepted a s c n m) :
    accepted b s c n m' ≤ accepted a s c n m := by
  have := available s c n
  unfold accepted at *
  omega

/-- One batch released at r can use exactly the slots from r on. -/
theorem batch (jobs r k : Nat) (c : Nat → Nat) :
    greedy (fun t => if t = r then jobs else 0) c (r + k) =
      min jobs (total c (r + k) - total c r) := by
  have before : ∀ t ≤ r, total (fun t => if t = r then jobs else 0) t = 0 := by
    intro t ht
    induction t with
    | zero => rfl
    | succ t ih => simp only [total, ih (by omega)]; rw [if_neg (by omega)]
  have start := before r (Nat.le_refl _)
  have none := available (fun t => if t = r then jobs else 0) c r
  cases k with
  | zero =>
    simp only [Nat.add_zero]
    omega
  | succ k =>
    have done : ∀ t, r < t → total (fun t => if t = r then jobs else 0) t = jobs := by
      intro t ht
      obtain ⟨i, rfl⟩ := Nat.exists_eq_add_of_le (Nat.succ_le_of_lt ht)
      clear ht
      induction i with
      | zero => simp [total, start]
      | succ i ih => rw [← Nat.add_assoc, total, ih, if_neg (by omega), Nat.add_zero]
    have tail := after_last _ c r k jobs done
    have grow := total_mono c r (k+1)
    omega

/-- Exact strict test for one batch. S counts slots after the old release and E
those opened by the earlier one. An interruption leaves S' and E'. -/
theorem amplifies_iff (m S E S' E' : Nat) (hS : S' ≤ S) (hE : E' ≤ E) :
    min m (S + E) - min m S < min m (S' + E') - min m S' ↔
      0 < E' ∧ m < S + E' ∧ S' < S ∧ S' < m := by
  omega

/-- The strict ranking holds for every count in the four intervals exactly when
it survives the worst endpoints. The normal window size drops out. -/
theorem robust_iff (m₁ m₂ S₁ S₂ s₁ s₂ e₁ e₂ : Nat)
    (hm : m₁ ≤ m₂) (hS : S₁ ≤ S₂) (hs : s₁ ≤ s₂) (he : e₁ ≤ e₂) :
    (∀ m S s e, m₁ ≤ m → m ≤ m₂ → S₁ ≤ S → S ≤ S₂ → s₁ ≤ s → s ≤ s₂ → e₁ ≤ e → e ≤ e₂ →
      0 < e ∧ m < S + e ∧ s < S ∧ s < m) ↔
    0 < e₁ ∧ m₂ < S₁ + e₁ ∧ s₂ < S₁ ∧ s₂ < m₁ := by
  constructor
  · intro h
    have x := h m₂ S₁ s₂ e₁ hm (by omega) (by omega) hS hs (by omega) (by omega) he
    have y := h m₁ S₁ s₂ e₁ (by omega) hm (by omega) hS hs (by omega) (by omega) he
    omega
  · intros
    omega

/-- One job is ready once its design r and another input s have both arrived.
Moving the design d days earlier moves readiness by exactly this much. -/
theorem ready_shift (r s d : Nat) (early : d ≤ r) :
    max r s - max (r - d) s = min d (r - s) := by
  omega

/-- Sharp bounds when each date is known only to an interval. A zero upper bound
means the design was never the last thing to arrive. -/
theorem ready_bounds (r₁ r₂ s₁ s₂ d x : Nat) (hr : r₁ ≤ r₂) (hs : s₁ ≤ s₂) (early : d ≤ r₁) :
    (∃ r s, r₁ ≤ r ∧ r ≤ r₂ ∧ s₁ ≤ s ∧ s ≤ s₂ ∧ max r s - max (r - d) s = x) ↔
      min d (r₁ - s₂) ≤ x ∧ x ≤ min d (r₂ - s₁) := by
  constructor
  · rintro ⟨r, s, _, _, _, _, rfl⟩
    omega
  · rintro ⟨low, high⟩
    by_cases h : r₁ - s₂ ≤ x
    · by_cases k : r₁ ≤ s₁ + x
      · by_cases l : r₂ < s₁
        · exact ⟨r₁, s₁, by omega⟩
        · exact ⟨s₁ + x, s₁, by omega⟩
      · exact ⟨r₁, r₁ - x, by omega⟩
    · exact ⟨r₁, s₂, by omega⟩

end ResearchLab.DeliveryWindow
