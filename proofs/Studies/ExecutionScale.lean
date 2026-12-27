import ResearchLab.Economics.ServiceMix
import Mathlib.Tactic.NormNum

/-! Quantities are the reviewed annual fleet stocks and modeled cumulative
arrivals. The allocation, usability, service requirements, local coverage
and complete-server rule are hypotheses. -/
namespace Studies.ExecutionScale
open ResearchLab.ServiceMix

/-- Tenths of an H100 equivalent and service in thousandths of a machine. -/
def envelope (cn us : ℝ) : Prop :=
  16475685 ≤ cn ∧ cn ≤ 28301625 ∧ 84682001 ≤ us ∧ us ≤ 149268138

noncomputable def C (h q : ℝ) := covered 2344856000 234485600 h q
noncomputable def U (h q : ℝ) := covered 408467000 40846700 h q

theorem three {cn us : ℝ} (inRange : envelope cn us) :
    U us 1 < C cn 1 ∧ C cn 4 < U us 4 ∧ U us 12 < C cn 12 := by
  obtain ⟨_,_,_,_⟩ := inRange
  unfold C U
  have h : (408467000:ℝ) < 2344856000 := by norm_num
  exact ⟨(reverse h).mpr (Or.inl (by linarith)),
    (lead h).mpr ⟨by linarith,by linarith⟩,(reverse h).mpr (Or.inr (by linarith))⟩

/-- The location with more served machines may have added fewer at 12. -/
theorem additions {cn us : ℝ} (inRange : envelope cn us) :
    C cn 12 - 234485600 < U us 12 - 40846700 := by
  obtain ⟨_,_,_,_⟩ := inRange
  unfold C U
  apply (incremental (by norm_num) (by linarith) (by norm_num)).mpr
  linarith

theorem high_local {cn us : ℝ} (inRange : envelope cn us) {k : ℝ} (share : 4/25 ≤ k) :
    ¬ ∃ x : ℝ, 0 ≤ x ∧
      covered 2344856 (k*2344856) cn x < covered 408467 (k*408467) us x := by
  obtain ⟨_,_,_,_⟩ := inRange
  rw [critical (by norm_num) (by norm_num) (by linarith) (by linarith) (by linarith)]
  have pos : 0 < 2344856*us - 408467*cn := by linarith
  exact not_lt.mpr ((div_le_iff₀ pos).mpr (by linarith [mul_le_mul_of_nonneg_right share pos.le]))

theorem cross :
    (20:ℝ)*20373960 < 408467000 ∧ (408467000:ℝ) < 21*20373960 ∧
    C 20373960 4 < U 117806078 4 ∧ U 117806078 2 < C 20373960 4 := by
  norm_num [C,U,covered]

theorem sizes (k : ℕ) :
    (2344856 ≤ k*24 ↔ 97703 ≤ k) ∧ (2344856 ≤ k*32 ↔ 73277 ≤ k) ∧
    (408467 ≤ k*24 ↔ 17020 ≤ k) ∧ (408467 ≤ k*32 ↔ 12765 ≤ k) := by
  exact ⟨bundles (by decide) (by decide) k,bundles (by decide) (by decide) k,
    bundles (by decide) (by decide) k,bundles (by decide) (by decide) k⟩

theorem chips :
    (97703:ℕ)*8 = 781624 ∧ (73277:ℕ)*8 = 586216 ∧
    (586216:ℕ) < 650000 ∧ (650000:ℕ) < 781624 ∧ (781624:ℕ) - 586216 = 195408 := by
  decide

theorem counts :
    (∀ a b : ℝ, 0 ≤ a → 0 ≤ b → b ≤ 5*113 → (359+b)/70 < (1088+a)/63) ∧
    (∀ a b : ℝ, 0 ≤ a → 0 ≤ b → b ≤ 2*113 → (390+b)/73 < (1368+a)/72) := by
  constructor <;> apply (failure (by norm_num) (by norm_num) (by norm_num)).mpr <;> norm_num

theorem overturn :
    (359+5*169:ℝ)/70 < 1088/63 ∧ 1088/63 < (359+5*170:ℝ)/70 ∧
    (390+2*498:ℝ)/73 < 1368/72 ∧ 1368/72 < (390+2*499:ℝ)/73 := by norm_num

def comparison : List (String × List Nat) := [
    ("fleets", [2344856, 408467, 16475685, 20373960, 28301625, 84682001, 117806078, 149268138]),
    ("similar", [408467000, 407479200, 427853160]),
    ("three", [250961285, 254859560, 262787225, 125528701, 158652778, 190114838, 300388340, 315981440, 347692100, 379574704, 408467000, 408467000, 432193820, 478973120, 574105100, 408467000, 408467000, 408467000]),
    ("threshold", [148953, 4336952, 579938, 9433875, 1771501772584, 14385139867537, 276627, 13918874, 289969, 3395660, 2842700353079, 19136871322532, 645463, 44264151, 579938, 5491895, 6026814988839, 38142501708137]),
    ("orders", [50, 24, 1950000, 19488, 781624, 50, 32, 2600000, 25984, 586216, 60, 24, 1950000, 19488, 781624, 60, 24, 1950000, 19488, 781624, 70, 0, 0, 0, 0, 70, 24, 1950000, 19488, 781624]),
    ("trials", [63, 1088, 70, 359, 75, 113, 72, 1368, 73, 390, 75, 113]),
    ("access", [650000, 13850000, 7428920, 722000, 136160, 102120]),
    ("power", [1612441, 2006030, 2730013, 5147037, 7287416, 9396655])]

end Studies.ExecutionScale
