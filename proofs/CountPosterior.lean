import Studies.CoolingMix
import Studies.AwardSelection

/-! One posterior draw per line on stdin. No verdicts or probabilities are
supplied by the sampler. The runner counts decisions using the study code. -/

open Studies.CoolingMix Studies.AwardSelection

def main : IO Unit := do
  let input ← IO.getStdin
  let names := #["copper", "together", "independent", "opposite", "signers", "tilted"]
  let mut yes := Array.replicate names.size (0 : Nat)
  let mut n := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let [some k, some j, some x, some y] :=
        (line.trimAscii.toString.splitOn " ").map String.toNat?
      | throw <| IO.userError s!"malformed draw {n+1}"
    unless 2 ≤ k && k ≤ 18 && 2 ≤ j && j ≤ 18 && 1 ≤ x && x ≤ 10 && 1 ≤ y && y ≤ 10 do
      throw <| IO.userError s!"draw outside support at {n+1}"
    let cu := 1000000 * k
    let ok := #[canComplete cu 0, canComplete cu (7000000*k),
      canComplete cu (7000000*j), canComplete cu (7000000*(20-k)),
      decide (worst 50 x < 6276 * 50), decide (worst 50 y < 6276 * 50)]
    for i in [:ok.size] do
      if ok[i]! then yes := yes.modify i (· + 1)
    n := n + 1
  if n == 0 then throw <| IO.userError "no draws"
  for name in names, count in yes do
    IO.println s!"{name} {count} {n-count}"
