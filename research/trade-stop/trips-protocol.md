# From a delivery specification to a verified program

## Test plan before the first scored run

29 December 2026. This is a synthetic method experiment. We know the five-trip example and have already sketched an exchange argument. The experiment tests an algorithm, not performance on a blind puzzle or the rate at which a model discovers proofs.

- The target is [Planner](../../proofs/ResearchLab/Economics/TripSpec.lean). Two trip types carry interchangeable units and cost positive whole credits per trip. Either can be bigger. Type X costs at least as much per unit as Y. Trips share a total limit and each has an independent cap. Surplus has no value or disposal charge. Deliver at least the requested quantity for minimum cost or prove that no plan suffices. Ties can go either way.
- Try to remove the need to enumerate trip counts from zero to the entire trip limit. First prove a uniform limit on how far to search from the least possible X count. Then try to prove whether one fewer position is safe across all demands and caps. Failure to prove a claim does not establish its negation.
- Score every case in the grid of capacities and prices 1 through 4 for each type, three caps each 0 through 3, and demand 0 through 13. Reorder the two types when necessary. Check feasibility and cost against independent enumeration of both counts. Include the original menu, a case beyond machine integers and a constructed failure of one modeling assumption.
- Separately generate 4,096 larger orders with Python Random seed 20261229. For each, draw two capacities and two prices from 1 through 128, a trip limit from 1 through 10,000 and each cap from 0 through that limit. Draw demand from 0 through the maximum delivery under those limits plus the larger capacity. Save a digest of the Lean predictions before comparing against an exact one-dimensional scan of all legal X counts. Any disagreement fails the comparison. The distribution tests arithmetic, not typical shipping costs.
- Timing is exploratory. Measure the algorithm with a fresh menu and compare to a conventional integer optimizer, an implementation of the same idea outside Lean and direct search. Include a difficult family with nearly equal price per unit. Record startup, proof checking and compilation separately. Do not report only wins. Keep exact machine times with method, version and environment. Development time includes choices of model and tests and is not an independent time trial.

## What counts as success

A checked program for all input sizes and no score discrepancies. A timing win is a separate claim. Preserve unsuccessful shortcuts, solver failures and any subsequent protocol changes in the research note. The first run and reruns are development on this machine. No general solver ranking or business forecast follows.
