import ResearchLab.Economics.PeakWindow
import Mathlib.Tactic.NormNum

/-! Each power tick is 10 kW applied for one hour.
A binding interval rules out the 2026 contract under any queue policy. -/
namespace Studies.HourlyService
open ResearchLab.PeakWindow ResearchLab.CurtailedStorage

theorem july {g : ℕ → ℝ}
    (event : net g 4386 - net g 4353 = 69108650) :
    ¬ Prefix g 8016 0 4 2400000 := by
  intro h
  have need := interval h 4353 33 (by decide)
  change ((33:ℝ)-4*(1-0))*2400000 ≤ net g 4386 - net g 4353 at need
  linarith

theorem extra {g : ℕ → ℝ}
    (event : net g 4386 - net g 4353 = 69108650)
    {d : ℝ} (admit : Prefix g 8016 0 d 2400000) : 4+491350/2400000 ≤ d := by
  have need := interval admit 4353 33 (by decide)
  norm_num at need
  linarith

theorem urgent {g : ℕ → ℝ} (floor : g 5029 = 859710)
    {d q : ℝ} (serve : Contract g 8760 (1/2) d q) : q ≤ 1719420 := by
  linarith [serve.1 5029 (by decide)]

theorem no_buffer {g : ℕ → ℝ} (floor : g 5029 = 859710)
    {q : ℝ} (hq : 0 ≤ q) (serve : Contract g 8760 0 0 q) : q ≤ 859710 := by
  have b := (contract_iff (by norm_num : (0:ℝ) ≤ 1) le_rfl hq).mp serve _ _
    (.run 5029 5030 (by decide) (by decide))
  rw [net_succ g 5029] at b
  norm_num at b
  linarith

theorem energy :
    (99685:ℕ)*8760*2733570 ≤ 100000*23871327035 ∧
    100000*23871327035 < (99695:ℕ)*8760*2733570 ∧
    10000*859710 < (3146:ℕ)*2733570 ∧
    (8760:ℕ)*2733570 - 23871327035 = 74746165 := by decide

theorem transfer :
    (859710:ℕ) < 1051035 ∧ (176:ℕ) < 633 ∧
    (21652109480:ℕ) < 21847816235 ∧
    98*2733570*8016 ≤ 100*(21652109480:ℕ) ∧
    (7112940:ℕ) ≤ 9600000 ∧ (10091350:ℕ) > 9600000 ∧
    (23491820:ℕ) ≤ 62400000 ∧
    (33-4:ℕ)*2400000 = 69108650 + 491350 ∧
    (69108650:ℕ) < 29*2400000 ∧ 10*2400000 < (24636033:ℕ) := by decide

/-- Maximum gain from x additional processors in every slot and y units
of pooled backup at hours of unused hardware. The counts are data premises. -/
theorem repair {g : ℕ → ℝ} {x y : ℝ}
    (gain : net g 4386 - net g 4353 ≤ 69108650 + 33*x + 20*y)
    (serve : Prefix g 8016 0 4 2400000) : 491350 ≤ 33*x+20*y := by
  have need := interval serve 4353 33 (by decide)
  norm_num at need
  linarith

theorem price {x y m b : ℝ} (hx : 0 ≤ x) (hy : 0 ≤ y) (hm : 0 ≤ m) (hb : 0 ≤ b)
    (need : 491350 ≤ 33*x + 20*y) :
    min (m/33) (b/20) * 491350 ≤ m*x + b*y := by
  let k := min (m/33) (b/20)
  have pos : 0 ≤ k := le_min (by linarith) (by linarith)
  have h : 33*k ≤ m := by linarith [show k ≤ m/33 from min_le_left _ _]
  have t : 20*k ≤ b := by linarith [show k ≤ b/20 from min_le_right _ _]
  calc
    _ ≤ k*(33*x+20*y) := mul_le_mul_of_nonneg_left need pos
    _ ≤ _ := by linarith [mul_le_mul_of_nonneg_right h hx,mul_le_mul_of_nonneg_right t hy]

def comparison : List (String × List Nat) := [
    ("physical2024", [8784, 2696810, 23611708915, 1799060, 512500, 329]),
    ("deadline2024", [1799060, 1, 1799060, 1, 2236981, 1, 22369810, 11, 577220585, 217, 72477530, 29, 3264003995, 1222, 577220585, 217, 23611708915, 8784, 466286285, 174]),
    ("emergency2024", [50, 0, 0, 0, 75, 22354750, 257985500, 24, 90, 62806900, 2071478900, 91, 95, 76290950, 4074640100, 218, 99, 87078190, 6854912760, 304, 100, 89775000, 7707012500, 329]),
    ("physical2025", [8760, 2733570, 23871327035, 859710, 237855, 200]),
    ("deadline2025", [859710, 1, 859710, 1, 4096235, 3, 1104092, 1, 14913101, 6, 1719420, 1, 5384817, 2, 1719420, 1, 4774265407, 1752, 1719420, 1]),
    ("emergency2025", [50, 50707500, 167836500, 6, 75, 119046750, 1453137750, 35, 90, 160050300, 3836854800, 91, 95, 173718150, 5277231400, 126, 99, 184652430, 6951237260, 182, 100, 187386000, 7474616500, 200])]

end Studies.HourlyService
