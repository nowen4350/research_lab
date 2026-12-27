import ResearchLab.Economics.JointService

/-! One trial per simulated robot. Each curve has four candidate fleet
sizes. Entries are accepted trials per thousand waves. A wave has no
specified duration. See the seed and rate checks in rondo_source.py. -/
namespace Studies.RobotDeadline
open ResearchLab.JointService

structure Curve where
  a : ℕ
  b : ℕ
  c : ℕ
  d : ℕ

def Curve.pack (w : Curve) := [w.a,w.b,w.c,w.d]

/-- Return the smallest load with maximal accepted volume. -/
def best (w : Curve) :=
  if w.b ≤ w.a ∧ w.c ≤ w.a ∧ w.d ≤ w.a then 16
  else if w.c ≤ w.b ∧ w.d ≤ w.b then 24
  else if w.d ≤ w.c then 32 else 48

def eligible (rate : ℕ) (w : Curve) :=
  if 48 * rate ≤ w.d then 48
  else if 32 * rate ≤ w.c then 32
  else if 24 * rate ≤ w.b then 24
  else if 16 * rate ≤ w.a then 16 else 0

def volume (w : Curve) (n : ℕ) :=
  if n = 16 then w.a else if n = 24 then w.b else if n = 32 then w.c else w.d

theorem chosen (w : Curve) (n : ℕ) :
    volume w n ≤ volume w (best w) := by
  unfold best
  split_ifs <;> simp [volume] <;> split_ifs <;> omega

def guaranteed : List Curve :=
  [⟨11168, 18528, 18432, 5952⟩,
   ⟨7328, 8016, 2368, 0⟩,
   ⟨11904, 16848, 16192, 6912⟩,
   ⟨7680, 8496, 3136, 0⟩]

def previous : List Curve :=
  [⟨10112, 16416, 12736, 0⟩,
   ⟨6944, 4656, 0, 0⟩,
   ⟨11008, 15552, 12864, 0⟩,
   ⟨6848, 5952, 0, 0⟩]

def favorable : List Curve :=
  [⟨11408, 19128, 24160, 26160⟩,
   ⟨10832, 15048, 16096, 16272⟩,
   ⟨12240, 18840, 23008, 26448⟩,
   ⟨11184, 15624, 16864, 18768⟩]

def completed : List Curve :=
  [⟨11328, 19008, 24000, 25920⟩,
   ⟨10752, 14928, 15936, 16896⟩,
   ⟨12160, 18720, 22848, 26208⟩,
   ⟨11104, 15504, 16704, 18528⟩]

theorem certified :
    guaranteed.map (eligible 600) = [24,0,24,0] ∧ previous.map (eligible 600) = [24,0,24,0] ∧
    guaranteed.map (eligible 700) = [24,0,24,0] ∧ previous.map (eligible 700) = [0,0,0,0] ∧
    guaranteed.map (eligible 500) = [32,0,32,0] ∧ previous.map (eligible 500) = [24,0,24,0] := by
  decide

theorem decision :
    guaranteed.map best = [24,24,24,24] ∧ favorable.map best = [48,48,48,48] ∧
    completed.map best = [48,48,48,48] ∧ previous.map best = [24,16,24,16] := by
  decide

/-- Different weights can reverse the guaranteed comparison at 24 and 4.5 Hz.
The first rule weights seeds equally. The second divides count envelopes by
each policy's own number of completed episodes. -/
theorem weighting :
    759 < (772:ℕ) ∧ 311*399 < (309:ℕ)*407 ∧ 309 < (311:ℕ) ∧
    266*407 < (325:ℕ)*399 := by decide

/-- One possible aggregate marginal envelope in thousandths, deliberately
forgetting any finer per-seed or episode constraints. -/
def equalSeed : Window := ⟨1000,787,985,797,995,by decide,by decide,by decide,by decide⟩

theorem accepted (x : ℕ) :
    possible equalSeed x ↔ 772 ≤ x ∧ x ≤ 797 := by
  rw [band]
  rfl

def comparison : List (String × List Nat) := [
    ("sizes", [96, 480, 50728, 10, 144, 19, 144]),
    ("first", [698, 713, 458, 677, 744, 765, 480, 699, 632, 647, 434, 635, 688, 721, 428, 665]),
    ("second", [772, 797, 334, 627, 702, 785, 354, 651, 759, 573, 751, 591]),
    ("main", guaranteed.flatMap Curve.pack),
    ("fixed", previous.flatMap Curve.pack),
    ("wave_best", favorable.flatMap Curve.pack),
    ("goal", completed.flatMap Curve.pack),
    ("premium", [18528, 16416, 21744, 8016, 6944, 13752, 16848, 15552, 22416, 8496, 6848, 15696]),
    ("weighted", [399, 266, 309, 407, 311, 325]),
    ("verdict", [2, 2, 1, 0, 4, 0, 0, 0, 0, 1]),
    ("thresholds", [24, 0, 24, 0, 32, 0, 32, 0, 0, 0, 0, 0, 24, 0, 24, 0])]

end Studies.RobotDeadline
