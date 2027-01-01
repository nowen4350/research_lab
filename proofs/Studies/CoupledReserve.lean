import ResearchLab.Economics.WorkGate

/-!
Two reciprocal repairs. All scales, response shapes, error bounds and
decision times belong to this synthetic experiment.
-/
noncomputable section
namespace Studies.CoupledReserve
open Set ResearchLab CoupledWork WorkResponse WorkGate WorkSignal

def durations (s : ℝ) := {h : ℝ | ∃ t, Complete (value s) t ∧ h = 256*t}

/-- Hours per full job evaluated at a fixed partner completion fraction. -/
def reading (s z : ℝ) := 256 * value s z
def probe := (3-Real.sqrt 3)/6
def best := 81 * Real.sqrt 3/16

/-- In these units an eight-hour error in the productivity test is 1/32. -/
def tested (q h : ℝ) := Protect q (1/32) (h/27)
def delayed (q h : ℝ) := Gate q (h/256)

theorem optimum (s : ℝ) : IsLeast (durations s) (768 - 27*|s|) := by
  obtain ⟨p,l⟩ := minimum s
  constructor
  · exact ⟨_,p,by unfold D;ring⟩
  · rintro _ ⟨t,p',rfl⟩
    have le := l (show t ∈ {z | Complete (value s) z} from p')
    unfold D at le
    linarith

theorem agreement (s : ℝ) : reading s 0 = 512 ∧ reading s (1/2) = 384 ∧
    reading s 1 = 256 ∧ reading s (1/4) = 448+24*s := by
  unfold reading value rate shape
  constructor
  · ring
  constructor
  · ring
  constructor <;> ring

theorem pure_plans :
    gain 0 = 0 ∧ gain 1 = 0 ∧ gain (3/4) = D ∧
    Complete shape (-gain 0) ∧ Complete shape (-gain 1) := by
  exact ⟨by norm_num [gain],by norm_num [gain],by norm_num [gain,D],
    serial_first (by norm_num [UnitI]),serial_first (by norm_num [UnitI])⟩

theorem benchmarks (s : ℝ) :
    Route (value s) 0 0 1 1 3 ∧
    768-27*s ∈ durations s ∧ 768+27*s ∈ durations s := by
  have p := clock (serial_first (h := 3/4) (by norm_num [UnitI])) s
  have q := clock (joint_first (h := 3/4) (by norm_num [UnitI])) s
  refine ⟨?_,⟨_,p,?_⟩,⟨_,q,?_⟩⟩
  · change Route (rate s shape) 0 0 1 1 3
    simpa [Complete,time,gain] using clock (serial_first (h := 0) (by norm_num [UnitI])) s
  · unfold time gain;ring
  · unfold time gain;ring

/-- The same fixed path rule is evaluated in every state compatible with a report. -/
theorem quarter : IsLeast {h | tested (1/4) h} 9 := by
  have opt := sharp (q := 1/4) (e := 1/32) (by norm_num) (by norm_num [shape])
  have eq : (1/32:ℝ) / shape (1/4) = 9/27 := by norm_num [shape]
  rw [eq] at opt
  refine ⟨opt.1,?_⟩
  intro l hl
  have h := opt.2 (show l/27 ∈ {h | Protect (1/4) (1/32) h} from hl)
  linarith

theorem uninformative {q : ℝ} (hq : q = 0 ∨ q = 1/2 ∨ q = 1) :
    IsLeast {h | tested q h} 27 := by
  have u : |shape q| ≤ 1/32 := by rcases hq with rfl|rfl|rfl <;> norm_num [shape]
  obtain ⟨p,l⟩ := flat u
  refine ⟨?_,?_⟩
  · change Protect q (1/32) (27/27)
    norm_num
    exact p
  · intro h hh
    have b := l (show h/27 ∈ {t | Protect q (1/32) t} from hh)
    linarith

theorem root_bounds : 1 ≤ Real.sqrt 3 ∧ Real.sqrt 3 ≤ 2 := by
  constructor <;> nlinarith [Real.sq_sqrt (by norm_num : (0:ℝ) ≤ 3),Real.sqrt_nonneg 3]

theorem probe_response : probe ∈ UnitI ∧ shape probe = Real.sqrt 3/18 := by
  have eq := Real.sq_sqrt (by norm_num : (0:ℝ) ≤ 3)
  unfold probe shape
  constructor
  · constructor <;> linarith [root_bounds]
  · linear_combination (-Real.sqrt 3/108)*eq

/-- No choice of test point or subsequent deterministic work path improves
this guaranteed regret. Every signal is allowed anywhere in its error band. -/
theorem best_probe : IsLeast {h | ∃ q ∈ UnitI, tested q h} best := by
  have hp : 0 < Real.sqrt 3 := by linarith [root_bounds]
  have eq := Real.sq_sqrt (by norm_num : (0:ℝ) ≤ 3)
  have mag : 0 < shape probe := by rw [probe_response.2];positivity
  have id : shape probe * (best/27) = 1/32 := by
    rw [probe_response.2];unfold best;linarith
  have small : best/27 ∈ UnitI := by
    unfold best;constructor <;> linarith [root_bounds]
  constructor
  · refine ⟨probe,probe_response.1,?_⟩
    unfold tested
    rw [show best / 27 = (1/32) / shape probe from
      (eq_div_iff mag.ne').mpr (by linarith)]
    exact reader mag (by norm_num)
  · rintro h ⟨q,hq,g⟩
    have ub : |shape q| ≤ shape probe := by
      apply (sq_le_sq₀ (abs_nonneg _) mag.le).mp
      rw [sq_abs, probe_response.2]
      linarith [peak hq]
    have h' := indistinguishable g small
      ((mul_le_mul_of_nonneg_right ub small.1).trans id.le)
    linarith

theorem gate_hours {q : ℝ} (hq : q ∈ Icc (0:ℝ) (1/4)) :
    IsLeast {h | delayed q h} (256 * delay q) := by
  have g := gate_minimum hq
  constructor
  · change Gate q (256 * delay q / 256)
    rw [mul_div_cancel_left₀ _ (by norm_num : (256:ℝ) ≠ 0)]
    exact g.1
  · intro h hh
    have l := g.2 (show h/256 ∈ {a | Gate q a} from hh)
    linarith

theorem quarter_gate : IsLeast {h | delayed (1/4) h} (357/16) ∧
    contact (1/4) = 5/8 ∧ 357/16 > (9:ℝ) := by
  have l := gate_hours (q := 1/4) (by norm_num)
  rw [delay_formula] at l
  norm_num [D,gain] at l
  exact ⟨l,by norm_num [contact],by norm_num⟩

theorem early_gate : IsLeast {h | delayed (1/16) h} (45525/4096) := by
  have l := gate_hours (q := 1/16) (by norm_num)
  rw [delay_formula] at l
  norm_num [D,gain] at l
  exact l

end Studies.CoupledReserve
