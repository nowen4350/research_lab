import Init.Data.Random
import Mathlib.Data.Nat.Choose.Basic
import Studies.CoolingMix
import Studies.AwardSelection

/-! Finite weights for the two audit examples in posterior-v1. With no
arguments, print exact true and false masses. For a larger experiment use
`posterior sample N SEED` to keep both sampling and decisions in Lean. -/

open Studies.CoolingMix Studies.AwardSelection

private def lots : Array Nat := Array.ofFn fun i : Fin 21 =>
  i.val.choose 2 * (20 - i.val).choose 2

private def failures (tilt : Nat) : Array Nat := Array.ofFn fun i : Fin 11 =>
  tilt ^ i.val * i.val * (50 - i.val).choose 9

private def mass (w : Array Nat) (ok : Nat → Bool) : Nat := Id.run do
  let mut s := 0
  for h : k in [:w.size] do
    if ok k then s := s + w[k]
  return s

private def report (name : String) (yes total : Nat) : IO Unit := do
  if total == 0 || yes > total then throw <| IO.userError "invalid total"
  IO.println s!"{name} {yes} {total - yes} {Float.ofNat yes / Float.ofNat total}"

/-- Optimize over all joint tables with these identical one-dimensional weights.
A failure needs k < 5 or j < 6. Pair as much mass as possible on k+j=10,
leaving residual mass on the diagonal. Pairing k with 20-k succeeds everywhere.
Check symmetry, support and that the exhibited failure mass saturates the cover. -/
private def bounds (w : Array Nat) : IO Unit := do
  unless w.size == 21 && w == w.reverse do throw <| IO.userError "asymmetric lot weights"
  let mut loss := 0
  for h : k in [:w.size] do
    let paired := if k ≤ 10 then min w[k] w[10 - k]! else 0
    loss := loss + paired
    if k + k < 11 then loss := loss + (w[k] - paired)
  let cap := mass w (· < 5) + mass w (· < 6)
  unless loss == cap do throw <| IO.userError "transport gap"
  report "minimum" (w.sum - loss) w.sum
  report "maximum" w.sum w.sum

private def exactCounts : IO Unit := do
  let total := lots.sum
  let fits := fun k j => canComplete (1000000 * k) (7000000 * j)
  report "copper" (mass lots fun k => fits k 0) total
  report "together" (mass lots fun k => fits k k) total
  -- lot_boundary reduces the independent case to one cumulative table.
  let mut tail := Array.replicate (lots.size + 1) 0
  for i in [:lots.size] do
    let k := lots.size - 1 - i
    tail := tail.set! k (tail[k + 1]! + lots[k]!)
  let mut win := 0
  for h : k in [:lots.size] do
    win := win + lots[k] * tail[11 - k]!
  report "independent" win (total * total)
  report "opposite" (mass lots fun k => fits k (20 - k)) total
  for (name, tilt) in [("signers", 1), ("tilted", 2)] do
    let w := failures tilt
    report name (mass w fun x => decide (worst 50 x < 6276 * 50)) w.sum
  bounds lots

private def cumulative (w : Array Nat) : Array Nat := Id.run do
  let mut c := #[]
  let mut s := 0
  for x in w do
    s := s + x
    c := c.push s
  return c

/-- Two base digits cover even the tilted weights. Discard the incomplete
final block so that reduction modulo the total adds no rounding bias. -/
private partial def draw (cdf : Array Nat) (g : StdGen) : Nat × StdGen :=
  let (lo, hi) := stdRange
  let base := hi - lo + 1
  let m := cdf.back!
  let (a, g) := stdNext g
  let (b, g) := stdNext g
  let t := (a - lo) * base + b - lo
  if t < base * base - (base * base) % m then
    let u := t % m
    (cdf.findIdx (· > u), g)
  else draw cdf g

private def sample (n seed : Nat) : IO Unit := do
  let l := cumulative lots
  let f := cumulative (failures 1)
  let t := cumulative (failures 2)
  let base := stdRange.2 - stdRange.1 + 1
  unless n > 0 && [l, f, t].all (fun w => 0 < w.back! && w.back! ≤ base * base) do
    throw <| IO.userError "invalid draw count or weights"
  let mut rng := mkStdGen seed
  let mut yes := Array.replicate 6 0
  for _ in [:n] do
    let (k, g) := draw l rng
    let (j, g) := draw l g
    let (x, g) := draw f g
    let (y, g) := draw t g
    rng := g
    -- lot_boundary and AwardSelection.cheaper eliminate the cost calculations.
    let ok := #[decide (11 ≤ k), decide (11 ≤ k + k),
      decide (11 ≤ k + j), decide (11 ≤ k + (20 - k)),
      decide (6 * x < 50), decide (6 * y < 50)]
    for h : i in [:ok.size] do
      if ok[i] then yes := yes.modify i (· + 1)
  for name in #["copper", "together", "independent", "opposite", "signers", "tilted"], y in yes do
    report name y n

def main (args : List String) : IO Unit := do
  match args with
  | [] => exactCounts
  | ["sample", n, s] =>
    if let (some count, some seed) := (n.toNat?, s.toNat?) then
      sample count seed
    else throw <| IO.userError "draw count and seed must be natural numbers"
  | _ => throw <| IO.userError "usage: posterior [sample N SEED]"
