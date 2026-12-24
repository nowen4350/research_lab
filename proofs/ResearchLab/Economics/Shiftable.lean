import ResearchLab.Economics.CurtailedStorage

/-! Unfinished work as storage space when a service or storage constraint is absent. -/
namespace ResearchLab.Shiftable
open ResearchLab.CurtailedStorage

/-- At each boundary s is charge and b is unfinished work. Each slot releases q.
    Completed work is b t + q - b (t+1). Spilling energy is permitted. -/
def Feasible (g : ℕ → ℝ) (n : ℕ) (q E B : ℝ) : Prop :=
  ∃ s b : ℕ → ℝ,
    (∀ t ≤ n, 0 ≤ s t ∧ s t ≤ E ∧ 0 ≤ b t ∧ b t ≤ B) ∧
    (∀ t < n, b (t+1) ≤ b t + q ∧
      s (t+1) + (b t + q - b (t+1)) ≤ s t + g t) ∧
    s n = s 0 ∧ b n = b 0

/-- Under these assumptions charge and room in the queue share one budget. -/
theorem queue_iff (g : ℕ → ℝ) (n : ℕ) (q E B : ℝ)
    (hg : ∀ t < n, 0 ≤ g t) (hq : 0 ≤ q) (hE : 0 ≤ E) (hB : 0 ≤ B) :
    Feasible g n q E B ↔ Fits (fun t => g t - q) n (E+B) := by
  constructor
  · rintro ⟨s, b, size, step, hs, hb⟩
    apply necessary
    refine ⟨fun t => s t + B - b t, ?_, ?_, ?_⟩
    · intro t ht
      obtain ⟨_, _, _, _⟩ := size t ht
      constructor <;> dsimp <;> linarith
    · intro t ht
      dsimp
      linarith [(step t ht).2]
    · dsimp
      rw [hs, hb]
  · intro fits
    obtain ⟨start, size, loop⟩ := automatic fits
    let z := fill (fun t => g t - q) (E+B) start
    let b := fun t => max 0 (B - z t)
    let s := fun t => z t + b t - B
    change z n = z 0 at loop
    have bounds (t : ℕ) (ht : t ≤ n) : 0 ≤ z t ∧ z t ≤ E + B := size t ht
    have lower (t : ℕ) : B - z t ≤ b t := le_max_right _ _
    have pos (t : ℕ) : 0 ≤ b t := le_max_left _ _
    have cycle : b n = b 0 := by unfold b; rw [loop]
    refine ⟨s, b, ?_, ?_, ?_, cycle⟩
    · intro t ht
      obtain ⟨lo, hi⟩ := bounds t ht
      refine ⟨?_, ?_, pos t, max_le hB (by linarith)⟩
      · unfold s
        linarith [lower t]
      · have ub : b t ≤ E + B - z t := max_le (by linarith) (by linarith)
        unfold s
        linarith
    · intro t ht
      have move : z (t+1) = min (E+B) (z t + (g t - q)) := rfl
      constructor
      · have enough : B - (b t + q) ≤ z (t+1) := by
          rw [move]
          exact le_min (by linarith [pos t]) (by linarith [lower t, hg t ht])
        exact max_le (by linarith [pos t]) (by linarith)
      · have use : z (t+1) ≤ z t + (g t - q) := move.trans_le (min_le_right _ _)
        unfold s
        linarith
    · unfold s
      rw [loop, cycle]

/-- With no battery the instantaneous work rate cannot exceed either
    the available supply or the processing limit. -/
def NoBattery (g : ℕ → ℝ) (n : ℕ) (q B P : ℝ) : Prop :=
  ∃ b : ℕ → ℝ, (∀ t ≤ n, 0 ≤ b t ∧ b t ≤ B) ∧
    (∀ t < n, 0 ≤ b t + q - b (t+1) ∧ b t + q - b (t+1) ≤ g t ∧
      b t + q - b (t+1) ≤ P) ∧ b n = b 0

theorem capped_iff (g : ℕ → ℝ) (n : ℕ) (q B P : ℝ)
    (hg : ∀ t < n, 0 ≤ g t) (hq : 0 ≤ q) (hB : 0 ≤ B) (hP : 0 ≤ P) :
    NoBattery g n q B P ↔ Fits (fun t => min (g t) P - q) n B := by
  have cut := queue_iff (fun t => min (g t) P) n q 0 B
    (fun t ht => le_min (hg t ht) hP) hq le_rfl hB
  rw [zero_add] at cut
  rw [← cut]
  constructor
  · rintro ⟨b, bounds, steps, loop⟩
    refine ⟨fun _ => 0, b, fun t h => ⟨le_rfl, le_rfl, bounds t h⟩, ?_, rfl, loop⟩
    intro t ht
    obtain ⟨lo, power, rate⟩ := steps t ht
    exact ⟨by linarith, add_le_add_right (le_min power rate) _⟩
  · rintro ⟨s, b, bounds, steps, _, loop⟩
    refine ⟨b, fun t h => (bounds t h).2.2, ?_, loop⟩
    intro t ht
    obtain ⟨lo, use⟩ := steps t ht
    have x := (bounds t (le_of_lt ht)).2.1
    have y := (bounds (t+1) ht).1
    have both : b t + q - b (t+1) ≤ min (g t) P := by linarith
    exact ⟨by linarith, le_trans both (min_le_left _ _), le_trans both (min_le_right _ _)⟩


end ResearchLab.Shiftable
