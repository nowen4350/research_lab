"""Check the two-party price guarantee against every feasible pair of trip counts."""

import os
import random
import subprocess

import trips

DRIVER = r"""
def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected case file")
  let out ← IO.getStdout
  for line in (← IO.FS.readFile path).splitOn "\n" do
    unless line.isEmpty do
      let cash :: rest := line.splitOn " " | throw (IO.userError "expected budget")
      let c ← IO.ofExcept (readCase (String.intercalate " " rest))
      match (Range.solve c.menu c.order cash.toNat!).val with
      | none => out.putStrLn "-"
      | some (x,y) => out.putStrLn s!"{x} {y}"
"""

CLOSE = (377, 233, 610, 377, 496, 496, 496, 49091)


def oracle(row, cash):
    a, b, u, v, t, x, y, d = row
    least, most = t + 1, -1
    for i in range(min(x, t) + 1):
        for j in range(min(y, t - i) + 1):
            if a * i + b * j >= d and u * i + v * j <= cash:
                least = min(least, t - i - j)
                most = max(most, t - i - j)
    return None if most < 0 else (least, most)


def cases():
    # Rotate budgets over the grid, then use near-optimal, loose and impossible prices.
    for k, row in enumerate(trips.grid()):
        yield k % 13, row
    rng = random.Random(59091)
    for _ in range(1024):
        a, b, u, v = (rng.randint(1, 255) for _ in range(4))
        t = rng.randint(1, 64)
        x, y = rng.randint(0, t), rng.randint(0, t)
        d = rng.randint(0, max(a, b) * t)
        row = (a, b, u, v, t, x, y, d)
        price = trips.sweep(row)
        if price is None:
            yield t * max(u, v), row
        else:
            for cash in (max(0, price - 1), price, price + rng.randrange(256), t * max(u, v)):
                yield cash, row
    for cash in range(79430, 79445):
        yield cash, CLOSE


def report(path, work):
    env = dict(os.environ, LEAN_PATH=str(work))
    src = "TripRange"
    mod = work / "ResearchLab" / "Economics" / (src + ".olean")
    subprocess.run(
        ["lean", "-o", mod, "-c", work / (src + ".c"), trips.LIB / (src + ".lean")],
        env=env,
        cwd=trips.ROOT / "proofs",
        check=True,
    )
    driver = (
        "import ResearchLab.Economics.TripRange\n"
        + trips.DRIVER.read_text().split("\n", 1)[1].split("def showCase", 1)[0]
        + DRIVER
    )
    (work / "Two.lean").write_text(driver)
    subprocess.run(["lean", "-c", "Two.c", "Two.lean"], cwd=work, env=env, check=True)
    units = ["TripSpec", "TripSearch", "FloorMinimum", "TripBlocks", "TripRange", "Two"]
    subprocess.run(
        ["leanc", "-O3", "-o", "two", *(s + ".c" for s in units)], cwd=work, env=env, check=True
    )
    path.write_bytes(trips.encode((c, *row) for c, row in cases()))
    out = subprocess.check_output([work / "two", path])
    tab = {}
    n = possible = flexible = 0
    for (cash, row), line in zip(cases(), out.decode().splitlines(), strict=True):
        target = oracle(row, cash)
        got = None if line == "-" else tuple(map(int, line.split()))
        if target != got:
            raise ValueError(f"range disagrees on {row} with {cash}: {got}, {target}")
        n += 1
        if got is not None:
            possible += 1
            flexible += got[0] != got[1]
        if row == CLOSE:
            tab[str(cash)] = None if got is None else list(got)
    if len(tab) != 15 or not flexible:
        raise ValueError("missing range checks")
    return dict(
        cases=n,
        possible=possible,
        distinct_ends=flexible,
        thresholds=tab,
        inputs=trips.digest(path.read_bytes()),
        outputs=trips.digest(out),
    )
